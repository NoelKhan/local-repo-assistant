"""Retrieval quality: does the right file (and line) show up in the top k?

A test set is JSON Lines, one question per line:

    {"q": "Which port does the server listen on?", "expect": ["src/server.py:12"]}

`expect` lists acceptable targets; "path" matches any chunk of that file and
"path:N" only a chunk whose line range contains N. A question is a hit at k
when any of the first k results matches any target.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence

from .chunker import Chunk


@dataclass
class Case:
    q: str
    expect: List[str]


@dataclass
class CaseResult:
    case: Case
    rank: Optional[int]  # 1-based rank of the first match, None if not in the results
    top: List[str]


def load_cases(path: Path) -> List[Case]:
    cases = []
    for n, line in enumerate(Path(path).read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("//"):
            continue
        obj = json.loads(line)
        if not obj.get("q") or not obj.get("expect"):
            raise ValueError("%s:%d needs q and expect" % (path, n))
        cases.append(Case(obj["q"], list(obj["expect"])))
    return cases


def matches(chunk: Chunk, target: str) -> bool:
    path, _, line = target.partition(":")
    if chunk.path != path:
        return False
    if not line:
        return True
    if line.startswith("p") and chunk.page is not None:
        return chunk.page == int(line[1:])
    return chunk.start <= int(line) <= chunk.end


def run(cases: Sequence[Case], search: Callable[[str, int], List[Chunk]], k: int = 5) -> List[CaseResult]:
    results = []
    for case in cases:
        chunks = search(case.q, k)
        found = next((i for i, c in enumerate(chunks, 1) if any(matches(c, t) for t in case.expect)), None)
        results.append(CaseResult(case, found, [c.cite for c in chunks]))
    return results


def metrics(results: Sequence[CaseResult], ks: Sequence[int] = (1, 3, 5)) -> Dict[str, float]:
    n = len(results) or 1
    out = {"questions": float(len(results))}
    for k in ks:
        out["hit@%d" % k] = sum(1 for r in results if r.rank and r.rank <= k) / n
    out["mrr"] = sum(1.0 / r.rank for r in results if r.rank) / n
    return out


def report(results: Sequence[CaseResult], m: Dict[str, float]) -> str:
    lines = ["| metric | value |", "|---|---|"]
    lines.append("| questions | %d |" % m["questions"])
    for key, value in m.items():
        if key != "questions":
            lines.append("| %s | %.2f |" % (key, value))
    misses = [r for r in results if not r.rank or r.rank > 1]
    if misses:
        lines += ["", "Not ranked first:", ""]
        for r in misses:
            lines.append(
                "- %s -> rank %s (expected %s; got %s)"
                % (r.case.q, r.rank or "miss", ", ".join(r.case.expect), r.top[0] if r.top else "nothing")
            )
    return "\n".join(lines)
