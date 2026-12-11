"""Find the files worth indexing under a folder and read them as text.

Text and code files are read directly. PDFs go through poppler's `pdftotext`
(one page per form feed), so each PDF line keeps its page number.
"""

from __future__ import annotations

import fnmatch
import os
import shutil
import subprocess  # nosec B404 - runs pdftotext only, with a list argv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List, Optional, Sequence

TEXT_EXTENSIONS = {
    # docs
    ".md",
    ".markdown",
    ".rst",
    ".txt",
    ".adoc",
    ".org",
    # code
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".go",
    ".rs",
    ".java",
    ".kt",
    ".swift",
    ".c",
    ".h",
    ".cc",
    ".cpp",
    ".hpp",
    ".cs",
    ".rb",
    ".php",
    ".scala",
    ".lua",
    ".sh",
    ".bash",
    ".zsh",
    ".fish",
    ".ps1",
    ".sql",
    ".r",
    ".jl",
    ".dart",
    ".ex",
    ".exs",
    ".hs",
    ".ml",
    ".vue",
    ".svelte",
    ".css",
    ".scss",
    ".html",
    ".tf",
    ".hcl",
    ".proto",
    # config
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
    ".conf",
    ".env.example",
    ".xml",
}
TEXT_NAMES = {"Makefile", "Dockerfile", "Justfile", "Procfile", "README", "LICENSE", "CHANGELOG"}
SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "node_modules",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".next",
    ".nuxt",
    "dist",
    "build",
    "target",
    ".gradle",
    ".idea",
    ".vscode",
    ".data",
    ".lra",
    "coverage",
    "htmlcov",
    ".terraform",
}
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "Cargo.lock", "go.sum"}
MAX_BYTES = 1_000_000


@dataclass
class Document:
    path: str  # relative to the indexed root, with forward slashes
    lines: List[str]
    pages: Optional[List[int]] = None  # page number per line, PDFs only


def load_ignore(root: Path) -> List[str]:
    """Patterns from .gitignore and .lraignore at the root (a pragmatic subset of gitignore)."""
    patterns: List[str] = []
    for name in (".gitignore", ".lraignore"):
        f = root / name
        if f.is_file():
            for line in f.read_text(errors="replace").splitlines():
                line = line.strip()
                if line and not line.startswith(("#", "!")):
                    patterns.append(line)
    return patterns


def ignored(rel: str, is_dir: bool, patterns: Sequence[str]) -> bool:
    name = rel.rsplit("/", 1)[-1]
    for pat in patterns:
        dir_only = pat.endswith("/")
        pat = pat.rstrip("/")
        if dir_only and not is_dir:
            continue
        if pat.startswith("/") or "/" in pat:
            if fnmatch.fnmatch(rel, pat.lstrip("/")):
                return True
        elif fnmatch.fnmatch(name, pat):
            return True
    return False


def wanted(path: Path) -> bool:
    if path.name in SKIP_FILES:
        return False
    if path.name in TEXT_NAMES or path.suffix.lower() == ".pdf":
        return True
    return path.suffix.lower() in TEXT_EXTENSIONS or path.name.endswith(".env.example")


def iter_files(root: Path) -> Iterator[Path]:
    """Yield indexable files under root in a stable order, skipping ignored folders."""
    root = root.resolve()
    patterns = load_ignore(root)
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root).replace(os.sep, "/")
        rel_dir = "" if rel_dir == "." else rel_dir + "/"
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in SKIP_DIRS and not d.endswith(".egg-info") and not ignored(rel_dir + d, True, patterns)
        )
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if wanted(path) and not ignored(rel_dir + name, False, patterns) and not path.is_symlink():
                yield path


def looks_binary(data: bytes) -> bool:
    return b"\0" in data[:4096]


def pdftotext_available() -> bool:
    return shutil.which("pdftotext") is not None


def read_pdf(path: Path) -> Document:
    """Text of a PDF via pdftotext -layout; pages are split on form feeds."""
    exe = shutil.which("pdftotext")
    if not exe:
        raise RuntimeError("pdftotext not found (install poppler) - skipping %s" % path.name)
    out = subprocess.run(  # nosec B603 - fixed executable, list argv
        [exe, "-layout", "-enc", "UTF-8", str(path), "-"], capture_output=True, timeout=120, check=True
    ).stdout.decode("utf-8", errors="replace")
    lines: List[str] = []
    pages: List[int] = []
    for number, page in enumerate(out.split("\f"), 1):
        for line in page.splitlines():
            lines.append(line.rstrip())
            pages.append(number)
    return Document(path=path.name, lines=lines, pages=pages)


def read_document(path: Path, root: Path) -> Optional[Document]:
    """Read one file, or return None when it is binary, empty or too big."""
    rel = path.resolve().relative_to(root.resolve()).as_posix()
    if path.stat().st_size > MAX_BYTES * (20 if path.suffix.lower() == ".pdf" else 1):
        return None
    if path.suffix.lower() == ".pdf":
        doc = read_pdf(path)
        doc.path = rel
        return doc if any(line.strip() for line in doc.lines) else None
    data = path.read_bytes()
    if not data.strip() or looks_binary(data):
        return None
    return Document(path=rel, lines=data.decode("utf-8", errors="replace").splitlines())
