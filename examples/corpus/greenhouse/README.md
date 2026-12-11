# greenhouse-controller

A small controller for a hobby greenhouse. It polls temperature, humidity and
soil-moisture sensors, applies a few rules, and drives a roof vent, a misting
pump and a circulation fan. A web dashboard shows the live state.

This is a synthetic sample project bundled with local-repo-assistant. Nothing
here controls real hardware.

## Quick start

```bash
make install        # creates .venv and installs the package
make run            # starts the controller and API on port 8040
open http://localhost:8040/dashboard
```

Use `make run DRY_RUN=1` to log actuator commands instead of sending them.

## Configuration

All settings come from environment variables (see `src/greenhouse/config.py`):

| variable          | default                  | meaning                                  |
|-------------------|--------------------------|------------------------------------------|
| `GH_PORT`         | `8040`                   | HTTP port for the API and dashboard      |
| `GH_POLL_SECONDS` | `15`                     | how often sensors are read               |
| `GH_DB`           | `/var/lib/greenhouse/history.sqlite` | where readings are stored    |
| `GH_TOKEN`        | (required)               | shared secret for `POST /override`       |
| `GH_DRY_RUN`      | `0`                      | `1` logs actuator commands only          |

## Layout

- `src/greenhouse/` - the controller: sensors, rules, actuators, API
- `web/dashboard.ts` - the browser dashboard
- `deploy/greenhouse.service` - systemd unit for a Raspberry Pi
- `docs/` - architecture, operations runbook, decision records
- `manual/hardware-manual.pdf` - wiring and maintenance schedule

## Tests

```bash
make test           # pytest, no hardware needed
```
