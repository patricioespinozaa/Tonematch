"""Ventaneo común a todos los análisis."""

from __future__ import annotations

import numpy as np

N_FFT = 4096  # ≈ 93 ms a 44,1 kHz: resolución de 10,8 Hz
HOP = 1024  # ≈ 23 ms
SILENCE_DB = -45.0  # tramas más de 45 dB por debajo de la más fuerte se ignoran


def frame_signal(y: np.ndarray, size: int, hop: int) -> np.ndarray:
    if len(y) < size:
        y = np.pad(y, (0, size - len(y)))
    n = 1 + (len(y) - size) // hop
    return np.lib.stride_tricks.sliding_window_view(y, size)[::hop][:n]


def frame_rms(frames: np.ndarray) -> np.ndarray:
    return np.sqrt(np.mean(frames.astype(np.float64) ** 2, axis=1))


def active_mask(rms: np.ndarray, rel_db: float = SILENCE_DB) -> np.ndarray:
    return rms > rms.max() * 10 ** (rel_db / 20)


def power_spectra(frames: np.ndarray, sample_rate: int) -> tuple[np.ndarray, np.ndarray]:
    """Espectro de potencia por trama (ventana de Hann) y sus frecuencias."""
    window = np.hanning(frames.shape[1])
    spec = np.abs(np.fft.rfft(frames * window, axis=1)) ** 2
    return spec, np.fft.rfftfreq(frames.shape[1], 1.0 / sample_rate)


def moving_average(x: np.ndarray, n: int) -> np.ndarray:
    if n <= 1 or len(x) < n:
        return np.full_like(x, x.mean() if len(x) else 0.0)
    kernel = np.ones(n) / n
    pad = n // 2
    xp = np.pad(x, (pad, n - 1 - pad), mode="edge")
    return np.convolve(xp, kernel, mode="valid")
