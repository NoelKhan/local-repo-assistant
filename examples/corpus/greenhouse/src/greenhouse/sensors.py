"""Sensor reads with retries. A sensor that keeps failing is reported as stale."""

import time
from dataclasses import dataclass
from typing import Callable, Dict, Optional

MAX_RETRIES = 3
BACKOFF_START_SECONDS = 0.2
# Capacitive humidity probes drift upwards; subtract this from every reading.
HUMIDITY_OFFSET = 0.0


@dataclass
class Reading:
    name: str
    value: Optional[float]
    stale: bool = False


def read_with_retry(name: str, read: Callable[[], float], sleep=time.sleep) -> Reading:
    delay = BACKOFF_START_SECONDS
    for attempt in range(MAX_RETRIES):
        try:
            value = read()
            if name == "humidity":
                value -= HUMIDITY_OFFSET
            return Reading(name, value)
        except OSError:
            if attempt < MAX_RETRIES - 1:
                sleep(delay)
                delay *= 2
    return Reading(name, None, stale=True)


def read_all(probes: Dict[str, Callable[[], float]]) -> Dict[str, Reading]:
    return {name: read_with_retry(name, fn) for name, fn in probes.items()}
