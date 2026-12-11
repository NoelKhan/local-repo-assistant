"""Settings, read once from the environment at start-up."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    port: int = 8040
    poll_seconds: float = 15.0
    db_path: str = "/var/lib/greenhouse/history.sqlite"
    token: str = ""
    dry_run: bool = False
    retention_days: int = 90


def load_settings(env=os.environ) -> Settings:
    token = env.get("GH_TOKEN", "")
    if not token:
        raise SystemExit("GH_TOKEN is required (see docs/operations.md)")
    return Settings(
        port=int(env.get("GH_PORT", "8040")),
        poll_seconds=float(env.get("GH_POLL_SECONDS", "15")),
        db_path=env.get("GH_DB", Settings.db_path),
        token=token,
        dry_run=env.get("GH_DRY_RUN", "0") == "1",
    )
