# 05: Embedding benchmark and batching

## Context (read these first)

- `README.md` sections "Embeddings (optional)" and "Retrieval quality"
- `src/local_repo_assistant/index.py` (`update`, `_update_file`, `search`)
- `src/local_repo_assistant/cli.py` (`Session.embedder`, `cmd_index`)

## Goal

Hybrid retrieval was measured with `nomic-embed-text` on 2026-12-11 (README, "Retrieval
quality"): hit@1 0.89 to 0.82 on the sample corpus, 0.33 to 0.56 on this repository.
The model is already pulled. Then:

1. Add `--embed-batch N` (default 32) so large files are embedded in batches, with a
   progress line every 100 chunks.
2. Re-measure BM25 vs hybrid on both test sets and update the README rows.
3. If hybrid loses on a set, try fusing with weights (e.g. lexical counted twice) and
   keep whichever wins on both sets; document the choice.

## Constraints

- Ollama only (no Python ML packages). Batching must not change stored results.
- Unit tests use `FakeClient.embed`; the measured numbers come from a real run.
- Don't make embeddings the default.

## Acceptance criteria

- `ci/run.sh --fast` passes with a test that batching calls the embedder ceil(n/N) times.
- `bin/lra index examples/corpus/greenhouse --embed-model nomic-embed-text` then
  `bin/lra eval -C examples/corpus/greenhouse examples/eval/greenhouse.jsonl` prints the hybrid numbers.
- `ci/run.sh` passes.

## Out of scope

- Other embedding providers, vector databases.

## Done means

- One PR with the README table extended (BM25 and hybrid rows), ROADMAP updated.
