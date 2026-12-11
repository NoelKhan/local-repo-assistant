# Architecture

The controller is one Python process with four parts that talk through plain
function calls. There is no message broker.

## Sensor poller

`sensors.read_all()` runs every `GH_POLL_SECONDS` (15 s by default). Each sensor
read is retried up to 3 times with exponential backoff starting at 200 ms. A
sensor that fails all retries is marked `stale` and the rules skip it, so one
broken probe never closes the vent by accident.

## Rule engine

`rules.evaluate()` turns the latest readings into desired actuator states. Rules
use hysteresis so the vent does not flap open and shut around a threshold. See
`src/greenhouse/rules.py` for the thresholds.

## Actuator queue

Desired states go into `ActuatorQueue`, which only sends a command when the state
actually changes and rate-limits to 4 commands per second. In dry-run mode it
logs the command instead.

## History store

Every reading and every actuator change is written to SQLite (`GH_DB`). Readings
older than 90 days are pruned nightly at 03:30 local time.

## API and dashboard

`api.py` serves `GET /status`, `GET /history?hours=N`, `POST /override` and the
static dashboard. The dashboard (`web/dashboard.ts`) polls `/status` every
10 seconds.

```
sensors -> rules -> actuator queue -> relays
    \________ history (SQLite) ______/
                  |
               HTTP API -> dashboard
```
