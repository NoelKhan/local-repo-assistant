"""Turn readings into desired actuator states.

Thresholds use hysteresis: the vent opens at VENT_OPEN_C and only closes again
once the air is HYSTERESIS_C below it.
"""

VENT_OPEN_C = 29.0
HYSTERESIS_C = 1.5
MIST_BELOW_HUMIDITY = 55.0
MIST_MAX_SECONDS = 120
FAN_ALWAYS_ON_ABOVE_C = 32.0
WATER_BELOW_SOIL = 0.30  # volumetric water content, 0..1


def vent_state(temp_c, currently_open):
    if temp_c is None:
        return currently_open  # stale sensor: keep what we have
    if temp_c >= VENT_OPEN_C:
        return True
    if temp_c <= VENT_OPEN_C - HYSTERESIS_C:
        return False
    return currently_open


def evaluate(readings, current):
    """readings: name -> Reading; current: actuator -> bool. Returns actuator -> bool."""
    temp = readings.get("temperature")
    hum = readings.get("humidity")
    soil = readings.get("soil")
    t = None if temp is None or temp.stale else temp.value
    desired = dict(current)
    desired["vent"] = vent_state(t, current.get("vent", False))
    desired["fan"] = bool(t is not None and t >= FAN_ALWAYS_ON_ABOVE_C) or desired["vent"]
    if hum is not None and not hum.stale:
        desired["mist"] = hum.value < MIST_BELOW_HUMIDITY
    if soil is not None and not soil.stale:
        desired["pump"] = soil.value < WATER_BELOW_SOIL
    return desired
