"""Cadena de "amplificador" y efectos sintéticos con parámetros conocidos.

Los filtros del tone stack son biquads RBJ (Audio EQ Cookbook), distintos de las
formas que usa el ajuste de `recommend/eq_model.py`: así la evaluación mide
también el error de modelo, como pasará con un amplificador real.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.signal import fftconvolve, lfilter

from tonematch.evaluation.synth import SR


def _biquad(
    kind: str, f0: float, gain_db: float, q: float, sr: int
) -> tuple[np.ndarray, np.ndarray]:
    a_lin = 10 ** (gain_db / 40)
    w0 = 2 * np.pi * f0 / sr
    cw, sw = np.cos(w0), np.sin(w0)
    alpha = sw / (2 * q)
    if kind == "peak":
        b = [1 + alpha * a_lin, -2 * cw, 1 - alpha * a_lin]
        a = [1 + alpha / a_lin, -2 * cw, 1 - alpha / a_lin]
    elif kind in ("lowshelf", "highshelf"):
        sq = 2 * np.sqrt(a_lin) * alpha
        if kind == "lowshelf":
            b = [
                a_lin * ((a_lin + 1) - (a_lin - 1) * cw + sq),
                2 * a_lin * ((a_lin - 1) - (a_lin + 1) * cw),
                a_lin * ((a_lin + 1) - (a_lin - 1) * cw - sq),
            ]
            a = [
                (a_lin + 1) + (a_lin - 1) * cw + sq,
                -2 * ((a_lin - 1) + (a_lin + 1) * cw),
                (a_lin + 1) + (a_lin - 1) * cw - sq,
            ]
        else:
            b = [
                a_lin * ((a_lin + 1) + (a_lin - 1) * cw + sq),
                -2 * a_lin * ((a_lin - 1) + (a_lin + 1) * cw),
                a_lin * ((a_lin + 1) + (a_lin - 1) * cw - sq),
            ]
            a = [
                (a_lin + 1) - (a_lin - 1) * cw + sq,
                2 * ((a_lin - 1) - (a_lin + 1) * cw),
                (a_lin + 1) - (a_lin - 1) * cw - sq,
            ]
    elif kind in ("lowpass", "highpass"):
        if kind == "lowpass":
            b = [(1 - cw) / 2, 1 - cw, (1 - cw) / 2]
        else:
            b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]
        a = [1 + alpha, -2 * cw, 1 - alpha]
    else:
        raise ValueError(kind)
    b, a = np.array(b), np.array(a)
    return b / a[0], a / a[0]


def eq(y, kind: str, f0: float, gain_db: float = 0.0, q: float = 0.707, sr: int = SR):
    b, a = _biquad(kind, f0, gain_db, q, sr)
    return lfilter(b, a, y)


def compressor(
    y,
    threshold_db: float = -24.0,
    ratio: float = 4.0,
    attack_ms: float = 5.0,
    release_ms: float = 120.0,
    sr: int = SR,
):
    """Compresor feed-forward con detector RMS de un polo (constante = attack)."""
    x = np.asarray(y, dtype=np.float64)
    a = np.exp(-1 / (attack_ms * 1e-3 * sr))
    env = np.sqrt(np.maximum(lfilter([1 - a], [1, -a], x**2), 0))
    level_db = 20 * np.log10(env / (env.max() + 1e-12) + 1e-9)
    over = np.maximum(level_db - threshold_db, 0)
    gain_db = -over * (1 - 1 / ratio)
    return y * 10 ** (gain_db / 20)


def drive(y, amount_db: float):
    if amount_db <= 0:
        return y
    g = 10 ** (amount_db / 20)
    peak = np.abs(y).max() + 1e-12
    return np.tanh(g * y / peak)


def delay(y, ms: float, feedback: float = 0.35, mix: float = 0.35, sr: int = SR):
    d = int(ms * 1e-3 * sr)
    a = np.zeros(d + 1)
    a[0], a[d] = 1.0, -feedback
    b = np.zeros(d + 1)
    b[d] = 1.0
    wet = lfilter(b, a, y)
    return (1 - mix) * y + mix * wet


def reverb(y, rt60: float, mix: float = 0.35, sr: int = SR, seed: int = 7):
    rng = np.random.default_rng(seed)
    n = int(rt60 * sr)
    t = np.arange(n) / sr
    ir = rng.normal(0, 1, n) * 10 ** (-3 * t / rt60)
    # Cola espectralmente neutra: el caso de evaluación mide solo la reverb, no un cambio de EQ.
    ir /= np.sqrt((ir**2).sum())
    wet = fftconvolve(y, ir)[: len(y)]
    wet *= np.sqrt((y**2).mean() / max((wet**2).mean(), 1e-20))
    return (1 - mix) * y + mix * wet


def tremolo(y, rate_hz: float, depth: float = 0.5, sr: int = SR):
    t = np.arange(len(y)) / sr
    return y * (1 - depth / 2 + (depth / 2) * np.sin(2 * np.pi * rate_hz * t))


def chorus(
    y,
    rate_hz: float = 1.0,
    depth_ms: float = 3.0,
    base_ms: float = 8.0,
    mix: float = 0.5,
    sr: int = SR,
):
    n = np.arange(len(y))
    delay_samples = (base_ms + depth_ms * np.sin(2 * np.pi * rate_hz * n / sr)) * 1e-3 * sr
    wet = np.interp(n - delay_samples, n, y, left=0.0)
    return (1 - mix) * y + mix * wet


@dataclass(frozen=True)
class Amp:
    """Patch sintético: drive -> tone stack -> compresor -> "caja" -> efectos."""

    drive_db: float = 0.0
    bass_db: float = 0.0
    middle_db: float = 0.0
    treble_db: float = 0.0
    presence_db: float = 0.0
    comp: bool = False
    reverb_rt60: float = 0.0
    delay_ms: float = 0.0
    tremolo_hz: float = 0.0
    chorus_hz: float = 0.0

    def __call__(self, y: np.ndarray, sr: int = SR) -> np.ndarray:
        x = eq(np.asarray(y, dtype=np.float64), "highpass", 70, sr=sr)
        x = drive(x, self.drive_db)
        x = eq(x, "lowshelf", 150, self.bass_db, 0.7, sr)
        x = eq(x, "peak", 650, self.middle_db, 0.8, sr)
        x = eq(x, "highshelf", 2500, self.treble_db, 0.7, sr)
        x = eq(x, "highshelf", 5000, self.presence_db, 0.7, sr)
        if self.comp:
            x = compressor(x, sr=sr)
        x = eq(x, "lowpass", 6500, q=0.6, sr=sr)  # caja 1x12 aproximada
        if self.chorus_hz:
            x = chorus(x, self.chorus_hz, sr=sr)
        if self.tremolo_hz:
            x = tremolo(x, self.tremolo_hz, sr=sr)
        if self.delay_ms:
            x = delay(x, self.delay_ms, sr=sr)
        if self.reverb_rt60:
            x = reverb(x, self.reverb_rt60, sr=sr)
        return (0.5 * x / (np.abs(x).max() + 1e-12)).astype(np.float32)
