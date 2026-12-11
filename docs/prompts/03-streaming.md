# 03: Stream answers token by token

## Context (read these first)

- `src/local_repo_assistant/ollama.py` (the transport ignores `stream` today)
- `src/local_repo_assistant/answer.py` (`llm_answer`)
- `src/local_repo_assistant/cli.py` (`cmd_ask`, `cmd_chat`, `print_answer`)
- `tests/test_answer.py`, `tests/conftest.py` (`FakeClient`)

## Goal

Mistral 7B takes 2-19 s per answer; nothing shows until it is done. Add
`Client.chat_stream(model, messages, options)` that yields text pieces from Ollama's
`/api/chat` with `stream: true` (newline-delimited JSON). `ask` and `chat` print pieces
as they arrive, then the checked citations and the source list as today. `--json`
stays non-streaming. The citation-only retry still works (buffer the first ~200 chars
before printing, and retry if they are citations only).

## Constraints

- Standard library only (`urllib` response iterated line by line).
- The transport stays injectable so tests need no Ollama: tests feed canned NDJSON lines.
- No change to `Answer` or `--json` output.

## Acceptance criteria

- `ci/run.sh --fast` passes, with tests for NDJSON parsing, an error mid-stream, and the retry.
- `ci/run.sh` passes; the live stage still asserts a rules.py citation.
- Manual: `bin/lra ask -C examples/corpus/greenhouse "how do I rotate the API token?"`
  shows the first words within about a second of the model starting.

## Out of scope

- Streaming in the web page (a later PR).

## Done means

- One PR, README "Commands" mentions `--no-stream`, ROADMAP updated.
