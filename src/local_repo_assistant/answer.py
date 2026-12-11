"""Turn retrieved chunks into a grounded answer with citations.

The model sees numbered sources and must cite them as [1], [2]. Afterwards each
[n] is mapped back to a real path:line range, and citations to sources that do
not exist are dropped and reported. Without a model, `extractive_answer` shows
the best passages, which still answers many "where is X?" questions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional, Sequence

from .index import Hit

DEFAULT_MODEL = "mistral:7b-instruct"
SMALL_MODEL = "hf.co/bartowski/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M"
MODEL_ALIASES = {"mistral": DEFAULT_MODEL, "qwen": SMALL_MODEL, "qwen2.5": SMALL_MODEL}

SYSTEM = """You answer questions about a local folder of files, using only the numbered sources given.
Rules:
- Cite every claim with the source number in square brackets, like [1] or [2][3].
- If the sources do not contain the answer, say "I could not find that in the indexed files." and stop.
- Be concise: a short paragraph or a few bullet points. Quote identifiers, commands and paths exactly.
- Never invent file names, functions or commands that are not in the sources."""

CITE = re.compile(r"\[(\d+)\]")


@dataclass
class Answer:
    text: str
    sources: List[Hit]
    cited: List[int] = field(default_factory=list)  # 1-based source numbers the text uses
    invalid: List[int] = field(default_factory=list)  # numbers that point at no source
    model: str = ""

    def references(self) -> List[str]:
        used = self.cited or list(range(1, len(self.sources) + 1))
        return ["[%d] %s" % (n, self.sources[n - 1].chunk.cite) for n in used]


def resolve_model(name: Optional[str]) -> str:
    if not name:
        return DEFAULT_MODEL
    return MODEL_ALIASES.get(name.lower(), name)


def format_sources(hits: Sequence[Hit], max_chars: int = 1800) -> str:
    parts = []
    for n, hit in enumerate(hits, 1):
        text = hit.chunk.text
        if len(text) > max_chars:
            text = text[:max_chars] + "\n..."
        parts.append("[%d] %s\n%s" % (n, hit.chunk.cite, text))
    return "\n\n".join(parts)


def build_prompt(question: str, hits: Sequence[Hit]) -> str:
    return "Sources:\n\n%s\n\nQuestion: %s\nAnswer (with [n] citations):" % (format_sources(hits), question)


def check_citations(text: str, n_sources: int):
    """Return (text with invalid [n] removed, sorted valid numbers, sorted invalid numbers)."""
    found = [int(m) for m in CITE.findall(text)]
    valid = sorted({n for n in found if 1 <= n <= n_sources})
    invalid = sorted({n for n in found if not 1 <= n <= n_sources})
    cleaned = CITE.sub(lambda m: m.group(0) if 1 <= int(m.group(1)) <= n_sources else "", text)
    return cleaned, valid, invalid


NOT_FOUND = "I could not find that in the indexed files."


def extractive_answer(question: str, hits: Sequence[Hit], lines_per_hit: int = 6) -> Answer:
    if not hits:
        return Answer(NOT_FOUND, [], model="extractive")
    out = ["Most relevant passages (no model used):"]
    for n, hit in enumerate(hits, 1):
        snippet = "\n".join("    " + line for line in hit.chunk.text.splitlines()[:lines_per_hit])
        out.append("[%d] %s\n%s" % (n, hit.chunk.cite, snippet))
    return Answer("\n".join(out), list(hits), list(range(1, len(hits) + 1)), model="extractive")


TRAILING_REFS = re.compile(r"\n\s*\[?(references|sources)\]?:?\s*\n.*\Z", re.IGNORECASE | re.DOTALL)
RETRY = "Answer the question in full sentences, then cite the sources like [1]. Do not reply with citations alone."


def strip_reference_list(text: str) -> str:
    """Drop a model-written "References:" block; the real list is printed from the sources."""
    return TRAILING_REFS.sub("", text).rstrip()


def citations_only(text: str) -> bool:
    return len(re.findall(r"[A-Za-z]{2,}", CITE.sub("", text))) < 3


def llm_answer(client, model: str, question: str, hits: Sequence[Hit], history: Sequence[dict] = ()) -> Answer:
    if not hits:
        return Answer(NOT_FOUND, [], model=model)
    messages = [{"role": "system", "content": SYSTEM}]
    messages.extend(history)
    messages.append({"role": "user", "content": build_prompt(question, hits)})
    options = {"temperature": 0.1, "num_ctx": 8192}
    raw = strip_reference_list(client.chat(model, messages, options=options).strip())
    if citations_only(raw):
        # Small models sometimes answer "[1] [2]" and nothing else; ask once more.
        messages += [{"role": "assistant", "content": raw}, {"role": "user", "content": RETRY}]
        raw = strip_reference_list(client.chat(model, messages, options=options).strip())
    text, cited, invalid = check_citations(raw, len(hits))
    return Answer(text, list(hits), cited, invalid, model)
