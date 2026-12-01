"""Guitarra sintética para evaluar con respuesta conocida (sin audio con derechos).

Cuerdas pulsadas con Karplus-Strong (lfilter), tocadas como riff, acordes,
staccato o notas sostenidas. Todo es determinista dada la semilla.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import lfilter

SR = 44_100


def midi_to_hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


def pluck(
    f0: float,
    seconds: float,
    *,
    sr: int = SR,
    brightness: float = 0.6,
    t60: float | None = None,
    rng: np.random.Generator,
) -> np.ndarray:
    """Una cuerda pulsada. `brightness` (0-1) filtra la excitación; `t60` = segundos hasta -60 dB."""
    n = int(seconds * sr)
    period = max(round(sr / f0), 2)
    if t60 is None:
        t60 = float(np.interp(f0, [80, 700], [4.0, 1.5]))
    g = 10 ** (-3 / (t60 * f0))
    burst = rng.uniform(-1, 1, period)
    burst = lfilter([brightness], [1, -(1 - brightness)], burst)
    exc = np.zeros(n)
    exc[: min(period, n)] = burst[: min(period, n)]
    a = np.zeros(period + 2)
    a[0], a[period], a[period + 1] = 1.0, -0.5 * g, -0.5 * g
    return lfilter([1.0], a, exc)


def _place(out: np.ndarray, sig: np.ndarray, start: int, mute_after: int | None, sr: int) -> None:
    sig = sig.copy()
    if mute_after is not None and mute_after < len(sig):
        fade = int(0.02 * sr)
        end = min(mute_after + fade, len(sig))
        sig[mute_after:end] *= np.linspace(1, 0, end - mute_after)
        sig[end:] = 0
    stop = min(start + len(sig), len(out))
    out[start:stop] += sig[: stop - start]


# Riff en mi menor pentatónica (MIDI), cómodo para guitarra.
RIFF = [40, 43, 45, 47, 50, 47, 45, 43, 52, 50, 47, 45]
CHORDS = [40, 45, 43, 38]  # raíces de power chords: E, A, G, D


def performance(
    pattern: str = "riff",
    *,
    seed: int = 0,
    transpose: int = 0,
    seconds: float = 6.0,
    brightness: float = 0.6,
    sr: int = SR,
) -> np.ndarray:
    """Una "toma" de guitarra limpia. Distintas semillas = distintas tomas del mismo músico."""
    rng = np.random.default_rng(seed)
    out = np.zeros(int(seconds * sr) + sr)
    t = 0.05
    i = 0
    while t < seconds:
        jitter = rng.normal(0, 0.008)
        start = int(max(t + jitter, 0) * sr)
        vel = rng.uniform(0.75, 1.0)
        if pattern == "chords" or pattern == "sustained":
            root = CHORDS[i % len(CHORDS)] + transpose
            dur = 0.5 if pattern == "chords" else 2.0
            for k, interval in enumerate((0, 7, 12)):
                sig = pluck(
                    midi_to_hz(root + interval), dur + 0.6, sr=sr, brightness=brightness, rng=rng
                )
                _place(out, vel * sig, start + k * int(0.006 * sr), int(dur * sr), sr)
        else:
            note = RIFF[i % len(RIFF)] + transpose
            dur = 0.25
            sig = pluck(midi_to_hz(note), 1.2, sr=sr, brightness=brightness, rng=rng)
            mute = int(0.18 * sr) if pattern == "staccato" else int(dur * sr)
            gap = 0.6 if pattern == "staccato" else dur
            _place(out, vel * sig, start, mute, sr)
            dur = gap
        t += dur
        i += 1
    out = out[: int(seconds * sr)]
    return (0.5 * out / np.abs(out).max()).astype(np.float32)
