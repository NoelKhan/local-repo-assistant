"""Send actuator commands only on change, at most MAX_COMMANDS_PER_SECOND."""

import logging
import time

MAX_COMMANDS_PER_SECOND = 4
log = logging.getLogger("greenhouse.actuators")


class ActuatorQueue:
    def __init__(self, driver, dry_run=False, clock=time.monotonic):
        self.driver = driver
        self.dry_run = dry_run
        self.clock = clock
        self.state = {}
        self.sent_at = []

    def apply(self, desired):
        for name, on in sorted(desired.items()):
            if self.state.get(name) == on:
                continue
            if not self._allowed():
                log.warning("rate limit hit; %s change deferred", name)
                continue
            if self.dry_run:
                log.info("dry-run: %s -> %s", name, "on" if on else "off")
            else:
                self.driver.set(name, on)
            self.state[name] = on

    def _allowed(self):
        now = self.clock()
        self.sent_at = [t for t in self.sent_at if now - t < 1.0]
        if len(self.sent_at) >= MAX_COMMANDS_PER_SECOND:
            return False
        self.sent_at.append(now)
        return True
