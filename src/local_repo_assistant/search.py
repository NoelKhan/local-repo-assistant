"""Ranking: BM25 over code-aware tokens, optional embedding cosine, fused by reciprocal rank.

BM25 needs no model at all. When the index also holds embeddings (built with
`--embed-model`), the two rankings are merged with reciprocal rank fusion, which
needs no score calibration between them.
"""

from __future__ import annotations

import math
import re
from collections import Counter
from typing import Dict, Iterable, List, Sequence, Tuple

WORD = re.compile(r"[A-Za-z][a-z]+|[A-Z]+(?![a-z])|[a-z]+|\d+")
STOPWORDS = frozenset(
    """a an and are as at be but by can do does for from has have how i if in into is it its of on or
    should so that the their then there these this to was we what when where which who why will with
    you your me my does did about which""".split()
)


def stem(word: str) -> str:
    """A tiny suffix stripper: enough for rotate/rotating/rotated and limits/limit to meet."""
    for suffix, keep in (("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3 and not word.endswith("ss"):
            word = word[: len(word) - len(suffix)] + keep
            break
    if word.endswith("e") and len(word) >= 5:
        word = word[:-1]
    return word


def tokenize(text: str) -> List[str]:
    """Lower-case terms; camelCase and snake_case identifiers are split into their words too."""
    out: List[str] = []
    for raw in re.findall(r"[A-Za-z0-9_]+", text):
        parts = [p.lower() for p in WORD.findall(raw)]
        whole = raw.lower().strip("_")
        if len(parts) > 1 and whole not in STOPWORDS:
            out.append(whole)
        out.extend(stem(p) for p in parts if p not in STOPWORDS and len(p) > 1)
    return out


class BM25:
    def __init__(self, docs: Sequence[Sequence[str]], k1: float = 1.2, b: float = 0.5):
        self.k1, self.b = k1, b
        self.tfs = [Counter(d) for d in docs]
        self.lens = [len(d) for d in docs]
        self.avg = (sum(self.lens) / len(docs)) if docs else 0.0
        df: Counter = Counter()
        for tf in self.tfs:
            df.update(tf.keys())
        n = len(docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}

    def scores(self, query: Iterable[str]) -> List[float]:
        terms = [t for t in set(query) if t in self.idf]
        out = []
        for tf, length in zip(self.tfs, self.lens):
            s = 0.0
            norm = self.k1 * (1 - self.b + self.b * length / (self.avg or 1))
            for t in terms:
                f = tf.get(t)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + norm)
            out.append(s)
        return out


def cosine(a: Sequence[float], b: Sequence[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def rank(scores: Sequence[float]) -> List[int]:
    """Indices with a positive score, best first (ties keep index order)."""
    return sorted((i for i, s in enumerate(scores) if s > 0), key=lambda i: (-scores[i], i))


def fuse(rankings: Sequence[Sequence[int]], k: int = 60) -> List[Tuple[int, float]]:
    """Reciprocal rank fusion of several best-first index lists."""
    fused: Dict[int, float] = {}
    for ranking in rankings:
        for pos, idx in enumerate(ranking):
            fused[idx] = fused.get(idx, 0.0) + 1.0 / (k + pos + 1)
    return sorted(fused.items(), key=lambda kv: (-kv[1], kv[0]))
