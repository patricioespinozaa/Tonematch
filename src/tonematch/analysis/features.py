"""Perfil tonal de una pista de guitarra: espectro por bandas, brillo, dinámica y saturación.

Todas las medidas son relativas (no dependen del volumen de la grabación), para que
se puedan comparar una grabación casera y una pista aislada de un disco.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

# Bandas pensadas para mapear a los controles típicos de un amplificador.
BANDS: dict[str, tuple[float, float]] = {
    "low": (80.0, 250.0),  # cuerpo / Bass
    "low_mid": (250.0, 800.0),  # "barro" / Bass-Middle
    "mid": (800.0, 2000.0),  # presencia en la mezcla / Middle
    "high_mid": (2000.0, 5000.0),  # mordida / Treble
    "presence": (5000.0, 10000.0),  # aire, fizz / Presence
}
ANALYSIS_RANGE = (80.0, 10000.0)

N_FFT = 4096
HOP = 1024
SILENCE_DB = -45.0  # tramas más de 45 dB por debajo de la más fuerte se ignoran


class AnalysisError(Exception):
    """La señal no permite un análisis fiable (silencio, demasiado corta…)."""


@dataclass(frozen=True)
class ToneProfile:
    duration_s: float
    active_ratio: float  # fracción de tramas con señal
    band_levels_db: dict[str, float]  # energía de cada banda relativa al total, en dB
    spectral_centroid_hz: float  # "brillo"
    spectral_flatness: float  # 0 = tonal puro, 1 = ruido; sube con la saturación
    crest_factor_db: float  # pico/RMS; baja con compresión y distorsión

    def to_dict(self) -> dict:
        return asdict(self)


def _frames(y: np.ndarray) -> np.ndarray:
    if len(y) < N_FFT:
        y = np.pad(y, (0, N_FFT - len(y)))
    n = 1 + (len(y) - N_FFT) // HOP
    idx = np.arange(N_FFT)[None, :] + HOP * np.arange(n)[:, None]
    return y[idx]


def analyze(samples: np.ndarray, sample_rate: int) -> ToneProfile:
    y = np.asarray(samples, dtype=np.float64)
    if y.ndim != 1:
        raise AnalysisError("Se esperaba audio mono.")
    if not np.any(y):
        raise AnalysisError("La señal es silencio.")

    frames = _frames(y)
    frame_rms = np.sqrt(np.mean(frames**2, axis=1))
    loudest = frame_rms.max()
    active = frame_rms > loudest * 10 ** (SILENCE_DB / 20)
    if active.sum() < 3:
        raise AnalysisError("Muy poca señal útil (menos de 3 tramas activas).")

    window = np.hanning(N_FFT)
    spec = np.abs(np.fft.rfft(frames[active] * window, axis=1)) ** 2
    power = spec.mean(axis=0)
    freqs = np.fft.rfftfreq(N_FFT, 1.0 / sample_rate)

    in_range = (freqs >= ANALYSIS_RANGE[0]) & (freqs < ANALYSIS_RANGE[1])
    total = power[in_range].sum()
    if total <= 0:
        raise AnalysisError("No hay energía entre 80 Hz y 10 kHz.")

    band_levels = {}
    for name, (lo, hi) in BANDS.items():
        mask = (freqs >= lo) & (freqs < hi)
        band_levels[name] = float(10 * np.log10(max(power[mask].sum(), 1e-20) / total))

    p = power[in_range]
    f = freqs[in_range]
    centroid = float((f * p).sum() / p.sum())
    flatness = float(np.exp(np.mean(np.log(p + 1e-20))) / (np.mean(p) + 1e-20))

    active_samples = frames[active].ravel()
    rms = np.sqrt(np.mean(active_samples**2))
    crest = float(20 * np.log10(np.abs(y).max() / max(rms, 1e-12)))

    return ToneProfile(
        duration_s=len(y) / sample_rate,
        active_ratio=float(active.mean()),
        band_levels_db=band_levels,
        spectral_centroid_hz=centroid,
        spectral_flatness=flatness,
        crest_factor_db=crest,
    )
