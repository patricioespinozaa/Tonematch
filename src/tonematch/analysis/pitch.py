"""Pitch (f0) per frame with YIN (de Cheveigné and Kawahara, 2002), vectorized with FFT."""

from __future__ import annotations

import numpy as np

FMIN = 70.0
FMAX = 1000.0
YIN_THRESHOLD = 0.15
VOICED_MAX_CMND = 0.25
INTEGRATION = 2048


def yin(frames: np.ndarray, sample_rate: int) -> tuple[np.ndarray, np.ndarray]:
    """f0 in Hz (NaN if there is no clear pitch) and quality (1 − minimum CMND) per frame."""
    tau_max = int(sample_rate / FMIN)
    tau_min = int(sample_rate / FMAX)
    w = INTEGRATION
    length = w + tau_max
    x = frames[:, :length].astype(np.float64)
    if x.shape[1] < length:
        x = np.pad(x, ((0, 0), (0, length - x.shape[1])))
    nfft = 1 << int(np.ceil(np.log2(length + w)))
    r = np.fft.irfft(np.conj(np.fft.rfft(x[:, :w], nfft)) * np.fft.rfft(x, nfft), nfft)[
        :, : tau_max + 1
    ]
    cs = np.concatenate([np.zeros((x.shape[0], 1)), np.cumsum(x**2, axis=1)], axis=1)
    taus = np.arange(tau_max + 1)
    energy_tau = cs[:, taus + w] - cs[:, taus]
    d = cs[:, [w]] + energy_tau - 2 * r
    d[:, 0] = 0
    cum = np.cumsum(d[:, 1:], axis=1)
    cmnd = np.ones_like(d)
    cmnd[:, 1:] = d[:, 1:] * taus[1:] / np.maximum(cum, 1e-12)

    f0 = np.full(len(x), np.nan)
    quality = np.zeros(len(x))
    search = cmnd[:, tau_min:]
    below = search < YIN_THRESHOLD
    for i in range(len(x)):
        row = search[i]
        if below[i].any():
            t = int(np.argmax(below[i]))
            while t + 1 < len(row) and row[t + 1] < row[t]:
                t += 1
        else:
            t = int(np.argmin(row))
        if row[t] > VOICED_MAX_CMND:
            continue
        tau = t + tau_min
        if 1 <= tau < tau_max:  # parabolic interpolation
            a, b, c = cmnd[i, tau - 1], cmnd[i, tau], cmnd[i, tau + 1]
            den = a - 2 * b + c
            tau = tau + (0.5 * (a - c) / den if abs(den) > 1e-12 else 0.0)
        f0[i] = sample_rate / tau
        quality[i] = 1 - row[t]
    return f0, quality
