"""Integrating Vimar instantaneous power into energy (kWh)."""
from __future__ import annotations

import math

# Above this interval between two integration steps Home Assistant itself was not
# running (VM paused, event loop stalled): that time is not integrated.
MAX_STEP_SECONDS = 600.0


class PowerIntegrator:
    """Sample-and-hold integration of a power reading pushed on change.

    The Vimar cloud sends a power value only when it changes, so while the
    WebSocket session is up the last value is still the current one: a steady
    load can go many minutes without an update. The old integration discarded
    any interval longer than 5 minutes, which lost most of the night-time
    consumption (issue found comparing with the kWh measured by Vimar).

    Here the last value is held until the next one, and a periodic tick keeps
    the energy growing between updates. Time is integrated only within the same
    cloud session: across a disconnection the value is unknown, so that gap is
    skipped, and a reconnection starts again from the fresh reading.
    """

    def __init__(self) -> None:
        self.power_w: float | None = None
        self._ts: float | None = None
        self._session: int | None = None

    def _step(self, now: float, session: int | None, connected: bool) -> float:
        kwh = 0.0
        if (
            connected
            and self.power_w is not None
            and self._ts is not None
            and session is not None
            and session == self._session
        ):
            dt = now - self._ts
            if 0 < dt <= MAX_STEP_SECONDS:
                kwh = self.power_w * dt / 3_600_000.0
        self._ts = now
        self._session = session if connected else None
        return kwh

    def sample(self, power_w: float, now: float, session: int | None, connected: bool) -> float:
        """New reading: energy of the interval just ended (at the previous power)."""
        kwh = self._step(now, session, connected)
        if math.isfinite(power_w) and power_w >= 0:
            self.power_w = power_w
        return kwh

    def tick(self, now: float, session: int | None, connected: bool) -> float:
        """No new reading: the previous power still holds."""
        kwh = self._step(now, session, connected)
        if not connected:
            self.power_w = None  # unknown until the next reading of a new session
        return kwh
