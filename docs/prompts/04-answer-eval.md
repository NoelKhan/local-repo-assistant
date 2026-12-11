# 04: Answer-quality eval per model

## Context (read these first)

- `src/local_repo_assistant/evaluate.py` (retrieval eval: the pattern to follow)
- `scripts/record_examples.py` and `examples/qa/*.md` (real answers from both models)
- `ci/live.sh` (how live checks skip without Ollama)

## Goal

Retrieval is measured; answers are not. Add `lra eval-answers -C PATH cases.jsonl -m MODEL`
where each case is `{"q": ..., "facts": ["29", "1.5"], "cite": ["src/greenhouse/rules.py"],
"none": false}`. Score per case: fact recall (share of facts present, case-insensitive),
citation hit (any cited source path in `cite`), and for `"none": true` cases whether the
answer says it could not find it. Print a table per model and mean scores; `--json` for CI.
Ship `examples/eval/greenhouse-answers.jsonl` with 12 cases including 2 unanswerable ones.

## Constraints

- No model judging another model: string checks only, so results are reproducible.
- Reuse `Session.answer` so the same retrieval and prompt are measured.
- The live CI stage runs it for `mistral:7b-instruct` with a floor of 0.7 fact recall,
  and prints SKIP: when Ollama or the model is missing.

## Acceptance criteria

- `ci/run.sh --fast` passes (unit tests use `FakeClient`).
- `bin/lra eval-answers -C examples/corpus/greenhouse examples/eval/greenhouse-answers.jsonl -m mistral`
  prints a table; record mistral and qwen results in the README.
- `ci/run.sh` passes.

## Out of scope

- Changing prompts to raise the score (separate PR, measured with this tool).

## Done means

- One PR, README gains an "Answer quality" table, ROADMAP updated.
