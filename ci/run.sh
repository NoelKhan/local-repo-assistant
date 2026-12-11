#!/usr/bin/env bash
# shellcheck disable=SC2329  # stage_* functions are called indirectly
# local-repo-assistant local CI. Usage: ci/run.sh [--fast]   (STAGES=a,b to pick stages)
#   full : preflight, static, unit, e2e, live (live skips when Ollama or the models are missing)
#   fast : preflight, static, unit; never touches the network or Ollama
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
ROOT=$PWD
FAST=0
for a in "$@"; do
  case "$a" in
    --fast) FAST=1 ;;
    -h|--help) sed -n 2,4p "$0"; exit 0 ;;
    *) echo "unknown option: $a" >&2; exit 64 ;;
  esac
done
if [ -n "${STAGES:-}" ]; then
  IFS=',' read -r -a RUN_STAGES <<<"$STAGES"
elif [ "$FAST" = 1 ]; then
  RUN_STAGES=(preflight static unit)
else
  RUN_STAGES=(preflight static unit e2e live)
fi

RUN_ID="$(date +%Y%m%d-%H%M%S)"
OUT="$ROOT/.data/ci/$RUN_ID"
mkdir -p "$OUT"
PY="${LRA_PYTHON:-$ROOT/.venv/bin/python}"
# Prefer the system Python 3 on macOS (any 3.9+ works; there are no runtime dependencies).
BASE_PY="${LRA_BASE_PYTHON:-}"
if [ -z "$BASE_PY" ]; then
  if [ -x /usr/bin/python3 ] && [ "$(uname)" = Darwin ]; then BASE_PY=/usr/bin/python3; else BASE_PY=python3; fi
fi
export PYTHONPYCACHEPREFIX="$ROOT/.data/pycache"
export PIP_CACHE_DIR="$ROOT/.data/pip-cache"
RESULTS=()
FAILED=0

stage_preflight() {
  if [ ! -x "$PY" ]; then
    echo "creating .venv from $BASE_PY"
    "$BASE_PY" -m venv "$ROOT/.venv" || return 1
    PY="$ROOT/.venv/bin/python"
  fi
  "$PY" -c 'import sys; assert sys.version_info >= (3, 9), sys.version; print(sys.version)' || return 1
  if ! "$PY" -c 'import pytest, pyflakes' 2>/dev/null; then
    "$PY" -m pip install -q pytest pyflakes || return 1
  fi
}

stage_static() {
  "$PY" -m compileall -q src tests scripts examples/corpus || return 1
  "$PY" -m pyflakes src tests scripts || return 1
  if command -v shellcheck >/dev/null; then shellcheck ci/*.sh bin/lra; else echo "shellcheck not installed; skipped"; fi
}

stage_unit() {
  "$PY" -m pytest -q -p no:cacheprovider
}

stage_e2e() {
  "$ROOT/ci/e2e.sh" "$PY" "$OUT"
}

stage_live() {
  "$ROOT/ci/live.sh" "$PY" "$OUT"
}

for s in "${RUN_STAGES[@]}"; do
  if ! declare -F "stage_$s" >/dev/null; then echo "unknown stage: $s" >&2; exit 64; fi
  printf '== %s\n' "$s"
  start=$(date +%s)
  stage_"$s" >"$OUT/$s.log" 2>&1
  rc=$?
  dur=$(( $(date +%s) - start ))
  status=pass
  if [ $rc -eq 0 ] && grep -q '^SKIP:' "$OUT/$s.log"; then status=skip; fi
  if [ $rc -ne 0 ]; then status=fail; FAILED=1; fi
  tail -n 3 "$OUT/$s.log" | sed 's/^/   /'
  printf '   -> %s (%ss)\n' "$status" "$dur"
  RESULTS+=("$s|$status|$dur")
  [ $rc -ne 0 ] && break
done

{
  echo "# local-repo-assistant CI $RUN_ID"
  echo
  echo "| stage | result | seconds |"
  echo "|---|---|---|"
  for r in "${RESULTS[@]}"; do IFS='|' read -r n st d <<<"$r"; echo "| $n | $st | $d |"; done
} >"$OUT/report.md"
{
  printf '{"run":"%s","ok":%s,"stages":[' "$RUN_ID" "$([ $FAILED = 0 ] && echo true || echo false)"
  sep=""
  for r in "${RESULTS[@]}"; do IFS='|' read -r n st d <<<"$r"; printf '%s{"name":"%s","result":"%s","seconds":%s}' "$sep" "$n" "$st" "$d"; sep=","; done
  printf ']}\n'
} >"$OUT/report.json"
echo "report: $OUT/report.md"
exit $FAILED
