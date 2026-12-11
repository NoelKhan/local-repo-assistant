# 2. Store history in SQLite, not Postgres

Status: accepted

## Context

The controller runs on a Raspberry Pi 4 with 2 GB of RAM. It writes one row per
sensor every 15 seconds, roughly 25,000 rows a day.

## Decision

Use SQLite in WAL mode, one file, owned by the controller process.

## Consequences

- No separate database service to install, back up or upgrade.
- Only the controller writes; the dashboard reads through the API, so SQLite's
  single-writer limit does not matter.
- If we ever run several greenhouses from one server, revisit this and move to
  Postgres with TimescaleDB.
