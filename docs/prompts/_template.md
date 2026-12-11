# NN: <feature name>

## Context (read these first)

- `README.md` (what the tool does, the commands, the limits)
- `src/local_repo_assistant/<module>.py` (the code this changes)
- `tests/test_<module>.py` (how it is tested today)
- <anything else specific>

## Goal

<One paragraph: the user-visible change and why it matters. Include the number to move
if it is a quality change, e.g. "hit@1 on examples/eval/self.jsonl from 0.61 to >= 0.75".>

## Constraints

- Python 3.9+, standard library only at runtime (tests may use pytest).
- Fully offline: no network calls except to Ollama on 127.0.0.1.
- Keep the CLI backwards compatible; new behaviour behind a flag if it could surprise.
- Write the failing tests first, then the code.
- If the index format changes, bump `SCHEMA_VERSION` in `index.py`.

## Acceptance criteria

- `ci/run.sh --fast` passes.
- `ci/run.sh` passes (e2e and live stages; live may print SKIP: without Ollama).
- <exact command and expected output, e.g. `bin/lra eval -C . examples/eval/self.jsonl --min-hit 0.75 -k 1`>

## Out of scope

- <things a session might be tempted to do that belong in another PR>

## Done means

- Tests and code merged in one PR with a Conventional Commit message.
- README and ROADMAP updated where behaviour or numbers changed.
