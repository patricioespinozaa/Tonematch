"""Live mode in the web interface (F0006): what to compare with, and one update after another.

Only the measurements of the references stay in memory, never audio. The browser keeps the
last seconds played and sends them again in each update.
"""

from __future__ import annotations

import secrets
import threading
from collections import OrderedDict
from dataclasses import dataclass

import numpy as np

from tonematch.recommend.calibration import Calibration
from tonematch.report import to_dict
from tonematch.service import LIVE_NEEDED_S, LIVE_WINDOW_S, LiveUpdate, Target, compare_live

MAX_SESSIONS = 4  # browser tabs; the least used one is forgotten
SAMPLE_RATES = (8_000, 192_000)
SOURCE_NAME = "En vivo"
# The window is trimmed to its length, but a little more than that is not an error.
MAX_BODY_BYTES = int(2 * LIVE_WINDOW_S * SAMPLE_RATES[1] * 1.2)


class LiveError(ValueError):
    """The update cannot be used."""


class SessionLost(LiveError):
    """The server does not know the session: it was restarted or there are too many tabs."""


@dataclass(frozen=True)
class Session:
    target: Target
    reference_names: list[str]


class LiveSessions:
    """Open sessions, shared by the request threads."""

    def __init__(self) -> None:
        self._sessions: OrderedDict[str, Session] = OrderedDict()
        self._lock = threading.Lock()

    def start(self, target: Target, reference_names: list[str]) -> dict:
        key = secrets.token_urlsafe(16)
        with self._lock:
            self._sessions[key] = Session(target, reference_names)
            while len(self._sessions) > MAX_SESSIONS:
                self._sessions.popitem(last=False)
        return {"session": key, "window_s": LIVE_WINDOW_S, "needed_s": LIVE_NEEDED_S}

    def _get(self, key: str) -> Session:
        with self._lock:
            if key not in self._sessions:
                raise SessionLost("La sesión en vivo se cerró. Empieza a escuchar otra vez.")
            self._sessions.move_to_end(key)
            return self._sessions[key]

    def update(self, query: dict[str, str], body: bytes, calibration: Calibration) -> dict:
        """Compare the last seconds: mono samples of 16 bits, little endian."""
        session = self._get(query.get("session", ""))
        rate = query.get("rate", "")
        low, high = SAMPLE_RATES
        if not (rate.isascii() and rate.isdigit() and low <= int(rate) <= high) or len(body) % 2:
            raise LiveError("No se entendió el audio de la entrada.")
        samples = np.frombuffer(body, dtype="<i2").astype(np.float32) / 32768
        target = session.target
        if query.get("moved") == "1":
            target = target.after_a_change()
        return _payload(compare_live(samples, int(rate), target, calibration), session)


def _payload(update: LiveUpdate, session: Session) -> dict:
    sources = {"mine": SOURCE_NAME, "reference": session.reference_names}
    return {
        "signal_s": round(update.signal_s, 1),
        "peak_db": None if update.peak_db is None else round(update.peak_db, 1),
        "clipped": update.clipped,
        "report": to_dict(update.comparison, sources) if update.comparison else None,
    }
