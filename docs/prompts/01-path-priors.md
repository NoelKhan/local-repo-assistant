# 01: Down-rank tests and docs for code questions

## Context (read these first)

- `README.md`, section "Retrieval quality"
- `src/local_repo_assistant/index.py` (`Index.search`, `index_tokens`)
- `src/local_repo_assistant/search.py` (`BM25`, `rank`, `fuse`)
- `examples/eval/self.jsonl` and the output of `bin/lra eval -C . examples/eval/self.jsonl`
- `tests/test_index.py`, `tests/test_cli.py`

## Goal

On real repos, `tests/test_search.py` often outranks `src/.../search.py` for "where is
BM25 implemented?", because tests repeat the same words. Add a path prior: multiply a
chunk's lexical score by a factor below 1 (start with 0.6) when its path is under
`tests/`, `test/`, `__tests__/`, `fixtures/`, `spec/`, or matches `test_*.py`, `*_test.go`,
`*.test.ts`, `*.spec.ts`, unless the question itself mentions test, tests, spec or fixture.
Do the same, with its own factor (start with 0.7), for prose docs (`*.md`, `*.rst`, `docs/`)
when the question asks where or how something is implemented, defined or computed and the
index also holds code. Today 9 of the 12 misses on the self set are README, `docs/prompts/`
or test chunks beating the source file. Raise hit@1 on `examples/eval/self.jsonl` from 0.33
to at least 0.6 without dropping hit@1 on `examples/eval/greenhouse.jsonl` below 0.89.

## Constraints

- Standard library only; keep the prior a small pure function in `search.py` with its own tests.
- Make the factors configurable with `--test-weight` and `--doc-weight` on `ask`, `search`, `eval` (1.0 disables it).
- Apply it before rank fusion, to the lexical scores only.
- Write the tests first.

## Acceptance criteria

- `ci/run.sh --fast` and `ci/run.sh` pass.
- `bin/lra eval -C . examples/eval/self.jsonl --json` shows `"hit@1"` >= 0.6.
- `bin/lra eval -C examples/corpus/greenhouse examples/eval/greenhouse.jsonl --json` shows `"hit@1"` >= 0.89.
- A unit test shows a question mentioning "tests" still ranks a test file first.

## Out of scope

- Embeddings, re-ranking, chunker changes.
- Language-specific parsing.

## Done means

- One PR `feat: down-rank tests and docs for code questions` with tests.
- README "Retrieval quality" table updated from `make eval`; ROADMAP item moved to Now.
