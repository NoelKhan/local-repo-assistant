# Worked Q&A: qwen

Real output of `bin/lra ask -C examples/corpus/greenhouse -m qwen "..."`, recorded with
`scripts/record_examples.py` on an M4 Mac (24 GB). Model: `hf.co/bartowski/Qwen2.5-1.5B-Instruct-GGUF:Q4_K_M`. BM25 retrieval, k=5.
Answers are pasted verbatim, mistakes included.

## At what temperature does the roof vent open, and when does it close again?

The roof vent opens at a temperature of 29.0°C and closes again once the air is 1.5°C below it.

Sources:

- `[1] src/greenhouse/rules.py:1-24`
- `[2] manual/hardware-manual.pdf:p1`
- `[3] README.md:1-39`
- `[4] docs/architecture.md:1-29`
- `[5] tests/test_rules.py:1-10`

_4.8 s_

## How do I rotate the API token?

To rotate the API token, follow these steps:

1. Generate a new token: `openssl rand -hex 24`.
2. Put it in `/etc/greenhouse/env` as `GH_TOKEN=...`.
3. Restart the greenhouse service: `sudo systemctl restart greenhouse`.
4. Update the token in any scripts that call `POST /override`.

Sources:

- `[1] docs/operations.md:1-32`
- `[2] src/greenhouse/api.py:1-13`
- `[3] src/greenhouse/api.py:14-27`
- `[4] README.md:1-39`
- `[5] src/greenhouse/config.py:17-27`

_3.8 s_

## Which GPIO pins are the relays wired to?

The relays are wired to GPIO 4, 17, 27, and 22. [1]

Sources:

- `[1] manual/hardware-manual.pdf:p1`

_2.0 s_

## Why did the project choose SQLite over Postgres?

The project chose SQLite over Postgres because it is simpler and does not require a separate database service to install, back up, or upgrade. SQLite's single-writer limit does not matter since only the controller writes to the history.

Sources:

- `[1] docs/decisions/0002-sqlite-over-postgres.md:1-13`
- `[2] docs/decisions/0002-sqlite-over-postgres.md:14-20`
- `[3] docs/architecture.md:30-41`
- `[4] docs/architecture.md:1-29`
- `[5] src/greenhouse/__init__.py:1`

_2.3 s_

## What happens if the temperature sensor keeps failing?

If the temperature sensor keeps failing, it is marked as `stale` and the rules skip it, so one broken probe never closes the vent by accident.

Sources:

- `[1] src/greenhouse/sensors.py:1-34`
- `[2] docs/architecture.md:1-29`
- `[3] docs/operations.md:1-32`
- `[4] src/greenhouse/rules.py:1-24`
- `[5] docs/operations.md:33-36`

_2.3 s_

## How often should the misting nozzles be cleaned?

According to the maintenance schedule in the hardware manual, the misting nozzles should be cleaned every 30 days with a vinegar soak.

Sources:

- `[1] manual/hardware-manual.pdf:p2`
- `[2] README.md:1-39`
- `[3] src/greenhouse/rules.py:25-38`
- `[4] src/greenhouse/rules.py:1-24`
- `[5] manual/hardware-manual.pdf:p1`

_2.2 s_

## Does the controller support MQTT?

I could not find that in the indexed files.

Sources:

- `[1] README.md:1-39`
- `[2] docs/decisions/0002-sqlite-over-postgres.md:1-13`
- `[3] src/greenhouse/__init__.py:1`
- `[4] docs/decisions/0002-sqlite-over-postgres.md:14-20`
- `[5] manual/hardware-manual.pdf:p1`

_1.3 s_
