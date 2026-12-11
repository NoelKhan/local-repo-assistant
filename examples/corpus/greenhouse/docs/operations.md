# Operations runbook

## Restarting the controller

```bash
sudo systemctl restart greenhouse
journalctl -u greenhouse -f
```

The unit restarts on failure after 5 seconds (see `deploy/greenhouse.service`).

## Alerts

| alert              | fires when                                   | first step                        |
|--------------------|----------------------------------------------|-----------------------------------|
| `SensorStale`      | a sensor has been stale for 5 minutes        | check the probe cable and GPIO 4  |
| `TempHigh`         | air temperature above 35 C for 10 minutes    | check the vent actuator moves     |
| `DiskAlmostFull`   | the history volume is over 85% full          | lower retention or move `GH_DB`   |

## Humidity sensor drift

Cheap capacitive humidity sensors drift upwards over months. If the dashboard
reads more than 5% above a reference hygrometer, set `HUMIDITY_OFFSET` in
`src/greenhouse/sensors.py` (it is subtracted from every reading) and restart.

## Rotating the API token

1. Generate a new token: `openssl rand -hex 24`.
2. Put it in `/etc/greenhouse/env` as `GH_TOKEN=...`.
3. `sudo systemctl restart greenhouse`.
4. Update the token in any scripts that call `POST /override`.

## Backups

The history database is copied nightly with `sqlite3 history.sqlite ".backup ..."`
to `/mnt/backup/greenhouse/`, keeping 14 copies.
