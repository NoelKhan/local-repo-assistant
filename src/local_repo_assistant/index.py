"""The on-disk index: one SQLite file per indexed folder, updated incrementally.

A file is re-read only when its size or mtime changed, and re-chunked only when
its content hash changed too. Files that disappeared are dropped. Embeddings are
optional; when an embedding model is set, only new or changed chunks are embedded.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional

from .chunker import Chunk, chunk_document
from .loader import iter_files, read_document
from .search import BM25, cosine, fuse, rank, tokenize

# Bump when the table layout, the chunker or the tokenizer changes: a stored index
# with another version is rebuilt from scratch on the next update.
SCHEMA_VERSION = "4"
Embedder = Callable[[List[str]], List[List[float]]]

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS files (
  path TEXT PRIMARY KEY, size INTEGER NOT NULL, mtime_ns INTEGER NOT NULL, sha1 TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks (
  id INTEGER PRIMARY KEY, path TEXT NOT NULL, start INTEGER NOT NULL, end INTEGER NOT NULL,
  page INTEGER, heading TEXT NOT NULL, text TEXT NOT NULL, tokens TEXT NOT NULL, embedding TEXT
);
CREATE INDEX IF NOT EXISTS chunks_path ON chunks(path);
"""


def default_index_path(root: Path) -> Path:
    return root / ".lra" / "index.sqlite"


@dataclass
class IndexStats:
    added: int = 0
    updated: int = 0
    unchanged: int = 0
    removed: int = 0
    skipped: List[str] = field(default_factory=list)
    chunks: int = 0
    embedded: int = 0

    def summary(self) -> str:
        line = "%d added, %d updated, %d unchanged, %d removed; %d chunks" % (
            self.added,
            self.updated,
            self.unchanged,
            self.removed,
            self.chunks,
        )
        if self.embedded:
            line += ", %d newly embedded" % self.embedded
        if self.skipped:
            line += "; skipped %d (%s)" % (len(self.skipped), ", ".join(self.skipped[:3]))
        return line


@dataclass
class Hit:
    chunk: Chunk
    score: float


def index_tokens(chunk: Chunk) -> List[str]:
    # The path and heading count as part of the text: "where is the config loader?" should find config.py.
    return tokenize(chunk.path.replace("/", " ") + " " + chunk.heading + " " + chunk.text)


def embed_text(model: str, text: str, query: bool) -> str:
    if "nomic" in model:
        return ("search_query: " if query else "search_document: ") + text
    return text


class Index:
    def __init__(self, root: Path, db_path: Optional[Path] = None):
        self.root = Path(root).resolve()
        self.db_path = Path(db_path) if db_path else default_index_path(self.root)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        marker = self.db_path.parent / ".gitignore"
        if self.db_path.parent.name == ".lra" and not marker.exists():
            marker.write_text("*\n")  # keep the index out of the indexed repo's git status
        # One request at a time (see web.py), so sharing the connection across threads is safe.
        self.db = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.db.executescript(SCHEMA)
        self._cache: Optional[tuple] = None

    def close(self) -> None:
        self.db.close()

    # -- metadata -------------------------------------------------------------
    def meta(self, key: str, default: str = "") -> str:
        row = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def set_meta(self, key: str, value: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, value))

    @property
    def embed_model(self) -> str:
        return self.meta("embed_model")

    # -- building -------------------------------------------------------------
    def update(
        self, embed_model: str = "", embedder: Optional[Embedder] = None, progress: Optional[Callable] = None
    ) -> IndexStats:
        """Bring the index in line with the folder. Returns what changed."""
        stats = IndexStats()
        if self.meta("schema") not in ("", SCHEMA_VERSION) or self.meta("embed_model") != embed_model:
            # A new schema or embedding model invalidates everything stored.
            self.db.execute("DELETE FROM files")
            self.db.execute("DELETE FROM chunks")
        self.set_meta("schema", SCHEMA_VERSION)
        self.set_meta("root", str(self.root))
        self.set_meta("embed_model", embed_model)
        known: Dict[str, tuple] = {r[0]: r[1:] for r in self.db.execute("SELECT path, size, mtime_ns, sha1 FROM files")}
        seen = set()
        for path in iter_files(self.root):
            if self.db_path.resolve() == path.resolve():
                continue
            rel = path.relative_to(self.root).as_posix()
            seen.add(rel)
            self._update_file(path, rel, known.get(rel), stats, embed_model, embedder)
            if progress:
                progress(rel)
        for rel in set(known) - seen:
            self.db.execute("DELETE FROM chunks WHERE path=?", (rel,))
            self.db.execute("DELETE FROM files WHERE path=?", (rel,))
            stats.removed += 1
        self.db.commit()
        stats.chunks = self.db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        self._cache = None
        return stats

    def _update_file(self, path, rel, old, stats, embed_model, embedder) -> None:
        st = path.stat()
        if old and old[0] == st.st_size and old[1] == st.st_mtime_ns:
            stats.unchanged += 1
            return
        sha = hashlib.sha1(path.read_bytes(), usedforsecurity=False).hexdigest()  # nosec B324 - change detection
        if old and old[2] == sha:
            self.db.execute("UPDATE files SET size=?, mtime_ns=? WHERE path=?", (st.st_size, st.st_mtime_ns, rel))
            stats.unchanged += 1
            return
        try:
            doc = read_document(path, self.root)
        except Exception as e:  # unreadable PDF, missing pdftotext, permissions
            stats.skipped.append("%s: %s" % (rel, str(e)[:80]))
            return
        chunks = chunk_document(doc) if doc else []
        vectors: List[Optional[List[float]]] = [None] * len(chunks)
        if embed_model and embedder and chunks:
            vectors = list(embedder([embed_text(embed_model, c.text, False) for c in chunks]))
            stats.embedded += len(chunks)
        self.db.execute("DELETE FROM chunks WHERE path=?", (rel,))
        self.db.executemany(
            "INSERT INTO chunks (path, start, end, page, heading, text, tokens, embedding) VALUES (?,?,?,?,?,?,?,?)",
            [
                (
                    c.path,
                    c.start,
                    c.end,
                    c.page,
                    c.heading,
                    c.text,
                    json.dumps(index_tokens(c)),
                    json.dumps(v) if v is not None else None,
                )
                for c, v in zip(chunks, vectors)
            ],
        )
        self.db.execute("INSERT OR REPLACE INTO files VALUES (?,?,?,?)", (rel, st.st_size, st.st_mtime_ns, sha))
        if old:
            stats.updated += 1
        else:
            stats.added += 1

    # -- querying -------------------------------------------------------------
    def _load(self):
        if self._cache is None:
            rows = self.db.execute(
                "SELECT path, start, end, page, heading, text, tokens, embedding FROM chunks ORDER BY path, start"
            ).fetchall()
            chunks = [Chunk(r[0], r[1], r[2], r[5], r[4], r[3]) for r in rows]
            bm25 = BM25([json.loads(r[6]) for r in rows])
            vectors = [json.loads(r[7]) if r[7] else None for r in rows]
            self._cache = (chunks, bm25, vectors)
        return self._cache

    def count(self) -> int:
        return self.db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]

    def search(self, query: str, k: int = 5, query_vector: Optional[List[float]] = None) -> List[Hit]:
        chunks, bm25, vectors = self._load()
        lexical = bm25.scores(tokenize(query))
        lexical_rank = rank(lexical)
        if query_vector is None or not any(v is not None for v in vectors):
            return [Hit(chunks[i], lexical[i]) for i in lexical_rank[:k]]
        dense = [cosine(query_vector, v) if v is not None else 0.0 for v in vectors]
        fused = fuse([lexical_rank[:100], rank(dense)[:100]])
        return [Hit(chunks[i], s) for i, s in fused[:k]]
