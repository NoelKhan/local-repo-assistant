"""Split documents into line-ranged chunks so every hit can be cited as path:start-end.

Chunks are windows of up to `max_lines` lines (40 by default). A window prefers to end just
before a Markdown heading, a top-level `def`/`class`/`function`, or a blank
line, so chunks follow the shape of the file instead of cutting mid-thought.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

from .loader import Document

BOUNDARY = re.compile(
    r"^(#{1,6}\s|(async\s+)?def\s|class\s|func\s|fn\s|function\s|export\s|pub\s+fn\s|interface\s|type\s|\S+:\s*$)"
)


@dataclass
class Chunk:
    path: str
    start: int  # 1-based, inclusive
    end: int  # 1-based, inclusive
    text: str
    heading: str = ""
    page: Optional[int] = None

    @property
    def cite(self) -> str:
        if self.page is not None:
            return "%s:p%d" % (self.path, self.page)
        if self.start == self.end:
            return "%s:%d" % (self.path, self.start)
        return "%s:%d-%d" % (self.path, self.start, self.end)


def _is_boundary(line: str) -> bool:
    return bool(BOUNDARY.match(line)) or not line.strip()


def _cut(lines: List[str], start: int, max_lines: int, min_lines: int) -> int:
    """Index just past the end of the window that starts at `start`."""
    hard_end = min(len(lines), start + max_lines)
    # Prefer to cut before a heading or definition, searching backwards from the window end.
    for i in range(hard_end - 1, start + min_lines - 1, -1):
        if lines[i].strip() and BOUNDARY.match(lines[i]):
            return i
    if hard_end == len(lines):
        return hard_end
    for i in range(hard_end, start + min_lines, -1):
        if not lines[i].strip():
            return i
    return hard_end


def _heading(lines: List[str], upto: int) -> str:
    for i in range(upto, -1, -1):
        if lines[i].startswith("#") and lines[i].lstrip("#").startswith(" "):
            return lines[i].lstrip("#").strip()
    return ""


def _spans(doc: Document):
    """(start, stop) line ranges to chunk independently: one per PDF page, else the whole file."""
    if not doc.pages:
        return [(0, len(doc.lines))]
    spans, begin = [], 0
    for i in range(1, len(doc.pages) + 1):
        if i == len(doc.pages) or doc.pages[i] != doc.pages[begin]:
            spans.append((begin, i))
            begin = i
    return spans


def chunk_document(doc: Document, max_lines: int = 40, min_lines: int = 10, overlap: int = 4) -> List[Chunk]:
    lines = doc.lines
    chunks: List[Chunk] = []
    is_md = doc.path.lower().endswith((".md", ".markdown", ".rst"))
    for lo, hi in _spans(doc):
        start = lo
        while start < hi:
            end = lo + _cut(lines[lo:hi], start - lo, max_lines, min_lines)
            body = "\n".join(lines[start:end]).strip()
            if body:
                page = doc.pages[start] if doc.pages else None
                heading = _heading(lines, start) if is_md else ""
                chunks.append(Chunk(doc.path, start + 1, end, body, heading, page))
            if end >= hi:
                break
            # Structural cuts start cleanly at the boundary; plain windows overlap a little.
            start = end if _is_boundary(lines[end]) else max(end - overlap, start + 1)
    return chunks
