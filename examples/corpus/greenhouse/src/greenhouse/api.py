"""HTTP API: status, history and manual overrides."""

import hmac
import json

OVERRIDE_MAX_MINUTES = 60


def check_token(headers, settings):
    given = headers.get("X-GH-Token", "")
    return hmac.compare_digest(given, settings.token)


def handle(method, path, headers, body, state, settings):
    """Return (status, json_body). `state` holds readings, actuators and overrides."""
    if method == "GET" and path == "/status":
        return 200, {"readings": state.readings, "actuators": state.actuators}
    if method == "GET" and path.startswith("/history"):
        return 200, {"rows": state.history(hours=24)}
    if method == "POST" and path == "/override":
        if not check_token(headers, settings):
            return 401, {"error": "bad or missing X-GH-Token"}
        req = json.loads(body or "{}")
        minutes = min(int(req.get("minutes", 15)), OVERRIDE_MAX_MINUTES)
        state.override(req["actuator"], bool(req["on"]), minutes)
        return 200, {"ok": True, "minutes": minutes}
    return 404, {"error": "not found"}
