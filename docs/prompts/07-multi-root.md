# 07: Several folders in one index

## Context (read these first)

- `src/local_repo_assistant/index.py` (`Index`, `default_index_path`, `update`)
- `src/local_repo_assistant/cli.py` (`Session`, `common`)
- `src/local_repo_assistant/chunker.py` (`Chunk.cite`)

## Goal

Ask one question across a repo and its docs folder, or several services. Add named
indexes: `lra index ~/code/api ~/code/web --name work` stores an index at
`$LRA_HOME/work.sqlite` (default `~/.lra/`; documented) with one root per path. Chunks
record their root; citations become `api:src/server.py:10-30`. `lra ask --name work "..."`
searches all roots. `lra index --name work` with no paths updates every root.

## Constraints

- Single-root behaviour and the `<root>/.lra/index.sqlite` default stay as they are.
- Root labels come from folder names; clashes get `-2`, `-3` suffixes.
- Bump `SCHEMA_VERSION`; tests use tmp folders only (never the real home directory:
  set `LRA_HOME` in tests).

## Acceptance criteria

- `ci/run.sh --fast` and `ci/run.sh` pass.
- A test indexes two tmp roots, edits one, and shows only that root's file is re-read.
- `bin/lra eval` accepts `root:path` targets.

## Out of scope

- Remote folders, syncing between machines.

## Done means

- One PR, README "Commands" documents `--name` and `LRA_HOME`, ROADMAP updated.
