# 02: Citation grounding check

## Context (read these first)

- `src/local_repo_assistant/answer.py` (`check_citations`, `llm_answer`, `Answer`)
- `src/local_repo_assistant/search.py` (`tokenize`)
- `examples/qa/mistral.md`: in "How do I rotate the API token?" the steps come from
  `docs/operations.md` but the model cites `api.py` and `config.py`
- `tests/test_answer.py`

## Goal

After the model answers, split the text into sentences and, for each `[n]` citation,
measure how many of the sentence's content tokens (via `tokenize`) appear in source n.
If a cited source shares fewer than 30% of them but another retrieved source shares
at least 60%, replace the citation with the better source and record the change. If no
source supports the sentence, mark it in `Answer.weak` (a new list of sentence indexes).
`ask` prints a short line under the sources: `(re-cited 2 sentences, 1 weakly supported)`.
`--json` includes `recited` and `weak`.

## Constraints

- Deterministic and offline: no second model call.
- Pure functions with unit tests on hand-written answers; keep `llm_answer` readable.
- Code blocks inside answers are not sentences: skip fenced blocks.

## Acceptance criteria

- `ci/run.sh --fast` passes; new tests cover re-citing, weak sentences and code fences.
- On the rotate-token example text with the five sources from `examples/qa/mistral.md`,
  a test shows the citations move to the `docs/operations.md` source.
- `ci/run.sh` passes.

## Out of scope

- Changing the prompt or retrieval.
- UI changes in the web page beyond showing the new note.

## Done means

- One PR with tests, README "How it works" mentions the check, ROADMAP updated.
