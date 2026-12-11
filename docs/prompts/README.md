# Prompts for growing local-repo-assistant with Claude

Each `NN-<feature>.md` file is a self-contained brief for one ROADMAP item. Paste
one into a fresh Claude Code session started in the repository root, and it has
what it needs: which files to read first, the goal, the constraints, and the exact
commands that must pass before the work counts as done.

## How to use them

1. Pick the next item in [ROADMAP.md](../../ROADMAP.md) and open its prompt.
2. Start a new session in the repo root and paste the whole file.
3. Let it write the tests first (the prompts ask for that), then the code.
4. Check the acceptance commands yourself before merging: `ci/run.sh --fast` always,
   `ci/run.sh` when the change touches indexing, answering or the CLI.
5. Update the ROADMAP (move the item to "Now") and, if retrieval changed, the
   numbers in the README's "Retrieval quality" table from `make eval`.

## Writing a new one

Copy [`_template.md`](_template.md). Keep each prompt to one pull request. Be
specific about files and commands; vague goals ("make it better") produce vague
changes. Say what is out of scope, so the session doesn't wander.

## The prompts

| file | roadmap item |
|---|---|
| [01-path-priors.md](01-path-priors.md) | down-rank tests and docs for code questions |
| [02-citation-grounding.md](02-citation-grounding.md) | check that citations support the sentence |
| [03-streaming.md](03-streaming.md) | stream answers token by token |
| [04-answer-eval.md](04-answer-eval.md) | score real answers per model |
| [05-embedding-benchmark.md](05-embedding-benchmark.md) | measure hybrid retrieval |
| [06-symbol-chunks.md](06-symbol-chunks.md) | chunks that follow functions and classes |
| [07-multi-root.md](07-multi-root.md) | several folders in one index |
