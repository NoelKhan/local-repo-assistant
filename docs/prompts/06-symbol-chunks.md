# 06: Symbol-aware chunks for Python and JS/TS

## Context (read these first)

- `src/local_repo_assistant/chunker.py` (`BOUNDARY`, `_cut`, `chunk_document`, `Chunk`)
- `src/local_repo_assistant/index.py` (schema, `index_tokens`, `SCHEMA_VERSION`)
- `tests/test_chunker.py`

## Goal

Line windows can split a function in half or join three unrelated ones. For `.py`
files, use `ast` to find top-level functions, classes and methods (with `end_lineno`)
and make each a chunk, merging tiny neighbours up to the 40-line budget and splitting
very long ones at blank lines. For `.js/.ts/.tsx`, find `function`, `class`, `export`
and arrow-function declarations and match braces to find their ends. Store the symbol
name in a new `symbol` column; include it in `index_tokens` and show citations as
`rules.py:31-38 (vent_state)`.

## Constraints

- Standard library only; fall back to the line chunker on syntax errors.
- Bump `SCHEMA_VERSION`. Keep `Chunk.cite` stable for files without symbols.
- Tests first, including a syntax-error file and a 200-line function.

## Acceptance criteria

- `ci/run.sh --fast` and `ci/run.sh` pass.
- `make eval`: neither test set's hit@1 drops; record the new numbers in the README.
- `bin/lra search -C examples/corpus/greenhouse "vent_state hysteresis"` shows a
  `src/greenhouse/rules.py` cite naming `vent_state`.

## Out of scope

- Other languages (Go, Rust): add them in follow-up PRs using the same interface.

## Done means

- One PR, README "How it works" updated, ROADMAP updated.
