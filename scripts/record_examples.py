#!/usr/bin/env python3
"""Re-record examples/qa/*.md: real answers from Ollama on the bundled corpus.

Usage: .venv/bin/python scripts/record_examples.py [MODEL_ALIAS ...]   (default: mistral qwen)
Needs Ollama running with the models installed. Output is written verbatim,
including any mistakes the model makes, so the examples stay honest.
"""

import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from local_repo_assistant.answer import resolve_model  # noqa: E402
from local_repo_assistant.cli import Session  # noqa: E402

CORPUS = ROOT / "examples" / "corpus" / "greenhouse"
QUESTIONS = [
    "At what temperature does the roof vent open, and when does it close again?",
    "How do I rotate the API token?",
    "Which GPIO pins are the relays wired to?",
    "Why did the project choose SQLite over Postgres?",
    "What happens if the temperature sensor keeps failing?",
    "How often should the misting nozzles be cleaned?",
    "Does the controller support MQTT?",
]


def record(alias: str) -> Path:
    model = resolve_model(alias)
    args = SimpleNamespace(root=str(CORPUS), index=None, k=5, no_llm=False, model=model)
    s = Session(args)
    s.refresh(quiet=True)
    out = [
        "# Worked Q&A: %s" % alias,
        "",
        'Real output of `bin/lra ask -C examples/corpus/greenhouse -m %s "..."`, recorded with' % alias,
        "`scripts/record_examples.py` on an M4 Mac (24 GB). Model: `%s`. BM25 retrieval, k=5." % model,
        "Answers are pasted verbatim, mistakes included.",
        "",
    ]
    for q in QUESTIONS:
        start = time.time()
        ans = s.answer(q)
        secs = time.time() - start
        out += ["## %s" % q, "", ans.text, "", "Sources:", ""]
        out += ["- `%s`" % r for r in ans.references()]
        if ans.invalid:
            out += ["- dropped citations to missing sources: %s" % ans.invalid]
        out += ["", "_%.1f s_" % secs, ""]
    dest = ROOT / "examples" / "qa" / ("%s.md" % alias)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(out))
    return dest


if __name__ == "__main__":
    for alias in sys.argv[1:] or ["mistral", "qwen"]:
        print(record(alias))
