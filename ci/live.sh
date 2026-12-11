#!/usr/bin/env bash
# live stage: real answers from Ollama on the sample corpus. Skips when Ollama or the model is missing.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
PY="${1:-.venv/bin/python}"
OUT="${2:-.data/ci/live}"
MODEL="${LRA_LIVE_MODEL:-mistral:7b-instruct}"
export PYTHONPATH="$PWD/src"
state=$("$PY" - "$MODEL" <<'PY'
import sys
from local_repo_assistant.ollama import Client
c = Client()
print("down" if not c.available() else ("ok" if c.has_model(sys.argv[1]) else "missing"))
PY
)
case "$state" in
  down) echo "SKIP: Ollama is not running at 127.0.0.1:11434"; exit 0 ;;
  missing) echo "SKIP: $MODEL is not installed in Ollama (set LRA_LIVE_MODEL)"; exit 0 ;;
esac
WORK="$OUT/live"; rm -rf "$WORK"; mkdir -p "$WORK"
cp -R examples/corpus/greenhouse "$WORK/greenhouse"; rm -rf "$WORK/greenhouse/.lra"
"$PY" -m local_repo_assistant.cli ask -C "$WORK/greenhouse" -m "$MODEL" --json \
  "At what temperature does the roof vent open?" | tee "$WORK/answer.json" || exit 1
"$PY" - "$WORK/answer.json" "$MODEL" <<'PY' || exit 1
import json, sys
a = json.load(open(sys.argv[1]))
assert a["model"] == sys.argv[2], "answer did not come from %s: %s" % (sys.argv[2], a["model"])
assert "29" in a["answer"], "expected 29 C in: %r" % a["answer"]
cited = [s["cite"] for s in a["sources"] if s["n"] in a["cited"]]
assert any(c.startswith("src/greenhouse/rules.py") for c in cited), "rules.py not cited: %s" % cited
print("live ok: %s cited %s" % (a["model"], ", ".join(cited)))
PY
