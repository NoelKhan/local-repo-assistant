#!/usr/bin/env bash
# e2e stage: the real CLI on a scratch copy of the sample corpus, no model needed.
# index -> ask (passages) -> eval floor -> edit/delete/add files -> incremental index -> web page.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
PY="${1:-.venv/bin/python}"
OUT="${2:-.data/ci/e2e}"
export LRA_PYTHON="$PY"
LRA() { PYTHONPATH="$PWD/src" "$PY" -m local_repo_assistant.cli "$@"; }
WORK="$OUT/e2e"
rm -rf "$WORK"; mkdir -p "$WORK"
cp -R examples/corpus/greenhouse "$WORK/greenhouse"
rm -rf "$WORK/greenhouse/.lra"
C="$WORK/greenhouse"
fail() { echo "FAIL: $*"; exit 1; }

LRA index "$C" 2>&1 | tee "$WORK/index1.txt" || fail "index"
grep -q "14 added" "$WORK/index1.txt" || fail "expected 14 files on first index"
LRA ask -C "$C" --no-llm --no-update "Which GPIO pin is the vent relay wired to?" >"$WORK/ask.txt" || fail "ask"
if command -v pdftotext >/dev/null; then
  head -2 "$WORK/ask.txt" | grep -q "manual/hardware-manual.pdf:p1" || fail "PDF page not ranked first"
else
  echo "pdftotext missing: PDF check skipped"
fi
LRA eval -C "$C" examples/eval/greenhouse.jsonl --min-hit 0.95 | tee "$WORK/eval.txt" || fail "hit@5 below 0.95"

# Incremental: one edit, one delete, one new file.
sed -i.bak 's/VENT_OPEN_C = 29.0/VENT_OPEN_C = 27.5/' "$C/src/greenhouse/rules.py" && rm "$C/src/greenhouse/rules.py.bak"
rm "$C/docs/decisions/0002-sqlite-over-postgres.md"
printf '# Notes\nThe greenhouse cat is called Basil.\n' >"$C/NOTES.md"
LRA index "$C" 2>&1 | tee "$WORK/index2.txt"
grep -q "1 added, 1 updated, 12 unchanged, 1 removed" "$WORK/index2.txt" || fail "incremental counts"
LRA search -C "$C" --no-update -k 1 "what is the cat called" | grep -q "NOTES.md" || fail "new file not searchable"

# Tiny web page: start, fetch, stop. Skips when local ports are not allowed (sandboxes).
PORT=$(( 20000 + RANDOM % 20000 ))
LRA serve -C "$C" --port "$PORT" --no-llm >"$WORK/serve.txt" 2>&1 &
SERVER=$!
for _ in $(seq 1 30); do curl -s "http://127.0.0.1:$PORT/" >/dev/null 2>&1 && break; sleep 0.2; done
if curl -s "http://127.0.0.1:$PORT/" | grep -q "local-repo-assistant"; then
  curl -s -X POST -H 'Content-Type: application/json' -d '{"q":"rotate the API token","no_llm":true}' \
    "http://127.0.0.1:$PORT/api/ask" | tee "$WORK/web.json" | grep -q '"cite": "docs/operations.md' || { kill "$SERVER"; fail "web api"; }
  echo "web page ok on port $PORT"
else
  echo "web check skipped: could not reach the server ($(tail -1 "$WORK/serve.txt"))"
fi
kill "$SERVER" 2>/dev/null; wait "$SERVER" 2>/dev/null
echo "e2e ok"
