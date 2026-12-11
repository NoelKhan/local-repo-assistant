# Worked Q&A: mistral

Real output of `bin/lra ask -C examples/corpus/greenhouse -m mistral "..."`, recorded with
`scripts/record_examples.py` on an M4 Mac (24 GB). Model: `mistral:7b-instruct`. BM25 retrieval, k=5.
Answers are pasted verbatim, mistakes included.

## At what temperature does the roof vent open, and when does it close again?

The roof vent opens at a temperature of 29.0 degrees Celsius [1]. It closes again once the air is 1.5 degrees Celsius below that temperature [1].

Sources:

- `[1] src/greenhouse/rules.py:1-24`

_9.7 s_

## How do I rotate the API token?

To rotate the API token, follow these steps as described in sources [2], [3], and [5]:

1. Generate a new token using the OpenSSL command:
   ```bash
   openssl rand -hex 24
   ```

2. Put the generated token in the `/etc/greenhouse/env` file as `GH_TOKEN=...`.

3. Restart the greenhouse controller with the following command:
   ```bash
   sudo systemctl restart greenhouse
   ```

4. Update the token in any scripts that call `POST /override`.

Sources:

- `[2] src/greenhouse/api.py:1-13`
- `[3] src/greenhouse/api.py:14-27`
- `[5] src/greenhouse/config.py:17-27`

_33.1 s_

## Which GPIO pins are the relays wired to?

The relays are wired to the following GPIO pins:

- Temperature and humidity probe (DHT22) connects to GPIO 4 [1]
- Roof vent relay connects to GPIO 17 [1]
- Misting pump relay connects to GPIO 27 [1]
- Circulation fan relay connects to GPIO 22 [1]

Sources:

- `[1] manual/hardware-manual.pdf:p1`

_14.8 s_

## Why did the project choose SQLite over Postgres?

The project chose SQLite over Postgres for the following reasons:

1. SQLite is used in WAL mode, one file, owned by the controller process [1].
2. No separate database service to install, back up or upgrade [2].
3. Only the controller writes; the dashboard reads through the API, so SQLite's single-writer limit does not matter [2].
4. If multiple greenhouses are run from one server in the future, they may move to Postgres with TimescaleDB [2].
5. The controller is a Python process with four parts that talk through plain function calls, and there is no message broker [4].
6. The history store writes every reading and every actuator change to SQLite (`GH_DB`) [4].

Sources:

- `[1] docs/decisions/0002-sqlite-over-postgres.md:1-13`
- `[2] docs/decisions/0002-sqlite-over-postgres.md:14-20`
- `[4] docs/architecture.md:1-29`

_29.1 s_

## What happens if the temperature sensor keeps failing?

If the temperature sensor keeps failing, it will be marked as stale in the system [2]. The rule engine will skip readings from stale sensors [2]. However, if the sensor remains stale for 5 minutes, an alert `SensorStale` will be triggered [3]. The first step for this alert is to check the probe cable and GPIO 4 [3]. If the issue persists, the sensor may need to be replaced or the system may need further troubleshooting.

Sources:

- `[2] docs/architecture.md:1-29`
- `[3] docs/operations.md:1-32`

_32.1 s_

## How often should the misting nozzles be cleaned?

The misting nozzles should be cleaned every 30 days [1].

Sources:

- `[1] manual/hardware-manual.pdf:p2`

_17.2 s_

## Does the controller support MQTT?

I could not find that in the indexed files. The greenhouse-controller project described in the provided sources does not mention MQTT support.

Sources:

- `[1] README.md:1-39`
- `[2] docs/decisions/0002-sqlite-over-postgres.md:1-13`
- `[3] src/greenhouse/__init__.py:1`
- `[4] docs/decisions/0002-sqlite-over-postgres.md:14-20`
- `[5] manual/hardware-manual.pdf:p1`

_14.9 s_
