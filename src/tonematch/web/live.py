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
from tonematch.service import (
    LIVE_NEEDED_S,
    LIVE_QUIET_S,
    LIVE_WINDOW_S,
    LiveUpdate,
    Target,
    compare_live,
)

MAX_SESSIONS = 4  # browser tabs; the least used one is forgotten
SAMPLE_RATES = (8_000, 192_000)
SOURCE_NAME = "En vivo"
NOT_UNDERSTOOD = "No se entendió el audio de la entrada."
# The window is trimmed to its length, but a little more than that is not an error.
MAX_CHANNELS = 8
MAX_BODY_BYTES = int(2 * MAX_CHANNELS * (LIVE_QUIET_S + LIVE_WINDOW_S) * SAMPLE_RATES[1] * 1.2)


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
        return {
            "session": key,
            "quiet_s": LIVE_QUIET_S,
            "window_s": LIVE_WINDOW_S,
            "needed_s": LIVE_NEEDED_S,
        }

    def _get(self, key: str) -> Session:
        with self._lock:
            if key not in self._sessions:
                raise SessionLost("La sesión en vivo se cerró. Empieza a escuchar otra vez.")
            self._sessions.move_to_end(key)
            return self._sessions[key]

    def update(self, query: dict[str, str], body: bytes, calibration: Calibration) -> dict:
        """Compare the last seconds.

        `body` has samples of 16 bits, little endian, with the channels interleaved: first
        `quiet` frames without playing and then what was played.
        """
        session = self._get(query.get("session", ""))
        rate = _whole(query, "rate", *SAMPLE_RATES)
        channels = _whole(query, "channels", 1, MAX_CHANNELS)
        if len(body) % (2 * channels):
            raise LiveError(NOT_UNDERSTOOD)
        samples = np.frombuffer(body, dtype="<i2").astype(np.float32).reshape(-1, channels).T
        quiet = _whole(query, "quiet", 1, samples.shape[1])
        samples = samples / 32768
        target = session.target
        if query.get("moved") == "1":
            target = target.after_a_change()
        update = compare_live(
            samples[:, :quiet],
            samples[:, quiet:],
            rate,
            target,
            calibration,
            any_noise=query.get("any_noise") == "1",
        )
        return _payload(update, session)


def _whole(query: dict[str, str], name: str, low: int, high: int) -> int:
    text = query.get(name, "")
    if not (text.isascii() and text.isdigit() and len(text) < 10 and low <= int(text) <= high):
        raise LiveError(NOT_UNDERSTOOD)
    return int(text)


def _payload(update: LiveUpdate, session: Session) -> dict:
    sources = {"mine": SOURCE_NAME, "reference": session.reference_names}
    return {
        "signal_s": round(update.signal_s, 1),
        "heard": update.heard,
        "report": to_dict(update.comparison, sources) if update.comparison else None,
    }
