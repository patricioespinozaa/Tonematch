"""Huellas de efectos temporales: repeticiones (delay) y modulación periódica.

- Delay: autocorrelación de la fuerza de ataque. El ritmo del riff aparece en
  las dos grabaciones y se cancela al comparar; un pico que solo tiene la
  referencia son repeticiones.
- Modulación: solo dentro de notas sostenidas (≥ 0,6 s), quitando el ataque y
  la caída natural con un polinomio. Se mide la amplitud de la mejor senoide
  en cada velocidad: del volumen total en dB (trémolo) y de la afinación de
  los parciales más fuertes en cents (chorus y vibrato desafinan la señal
  procesada con la LFO; un flanger o phaser también desplaza los picos).
"""

from __future__ import annotations

import itertools

import numpy as np

DELAY_STEP_S = 0.005
DELAY_LAGS_S = np.arange(0.08, 1.2 + 1e-9, DELAY_STEP_S)
MOD_RATES_HZ = np.arange(0.75, 12.0 + 1e-9, 0.25)
MIN_SEGMENT_S = 0.6
SKIP_ATTACK_S = 0.12


def onset_autocorrelation(env_db: np.ndarray, dt: float) -> np.ndarray:
    """Autocorrelación normalizada de la fuerza de ataque en los retardos de delay."""
    step = max(round(DELAY_STEP_S / dt), 1)
    lag = max(int(0.01 / dt), 1)
    flux = np.zeros_like(env_db)
    flux[lag:] = np.maximum(env_db[lag:] - env_db[:-lag], 0)
    n = len(flux) // step
    o = flux[: n * step].reshape(n, step).sum(axis=1)
    o = o - o.mean()
    if n < 10 or not np.any(o):
        return np.zeros(len(DELAY_LAGS_S))
    nfft = 1 << int(np.ceil(np.log2(2 * n)))
    ac = np.fft.irfft(np.abs(np.fft.rfft(o, nfft)) ** 2, nfft)[:n]
    ac /= ac[0]
    idx = np.round(DELAY_LAGS_S / DELAY_STEP_S).astype(int)
    return np.where(idx < n, ac[np.minimum(idx, n - 1)], 0.0)


def _sinusoid_amplitudes(series: np.ndarray, rate: float) -> np.ndarray:
    """Amplitud (unidades de la serie) de la senoide que mejor ajusta cada velocidad."""
    t = np.arange(len(series)) / rate
    x = np.polyval(np.polyfit(t, series, 2), t)
    resid = series - x
    amps = np.zeros(len(MOD_RATES_HZ))
    for i, f in enumerate(MOD_RATES_HZ):
        if f * t[-1] < 1.0:  # al menos un ciclo completo
            continue
        basis = np.stack([np.sin(2 * np.pi * f * t), np.cos(2 * np.pi * f * t)], axis=1)
        coef, *_ = np.linalg.lstsq(basis, resid, rcond=None)
        amps[i] = np.hypot(*coef)
    return amps


def _segments(onset_s: np.ndarray, total_s: float) -> list[tuple[float, float]]:
    bounds = list(onset_s) + [total_s]
    return [
        (a + SKIP_ATTACK_S, b - 0.05)
        for a, b in itertools.pairwise(bounds)
        if b - a >= MIN_SEGMENT_S
    ]


def _peak_tracks(power: np.ndarray, freqs: np.ndarray, n_peaks: int = 3) -> np.ndarray:
    """Frecuencia (cents) de los `n_peaks` parciales más fuertes entre 150 y 1500 Hz, por trama."""
    band = np.flatnonzero((freqs >= 150) & (freqs <= 1500))
    mean = power[:, band].mean(axis=0)
    # Picos locales del espectro medio de la nota, separados al menos 4 bins.
    cand = [i for i in range(1, len(band) - 1) if mean[i] >= mean[i - 1] and mean[i] >= mean[i + 1]]
    cand.sort(key=lambda i: mean[i], reverse=True)
    picked: list[int] = []
    for i in cand:
        if all(abs(i - j) >= 4 for j in picked):
            picked.append(i)
        if len(picked) == n_peaks:
            break
    df = freqs[1] - freqs[0]
    tracks = []
    for i in picked:
        k0 = band[i]
        lo, hi = max(k0 - 2, 1), min(k0 + 3, power.shape[1] - 1)
        k = lo + np.argmax(power[:, lo:hi], axis=1)
        a, b, c = (np.log(power[np.arange(len(k)), k + d] + 1e-20) for d in (-1, 0, 1))
        den = a - 2 * b + c
        offset = np.where(np.abs(den) > 1e-12, 0.5 * (a - c) / den, 0.0)
        f = (k + np.clip(offset, -0.5, 0.5)) * df
        tracks.append(1200 * np.log2(np.maximum(f, 1.0)))
    return np.array(tracks)


def _single_note(power: np.ndarray, freqs: np.ndarray, min_corr: float = 0.85) -> bool:
    """True si el espectro (150 Hz–2 kHz, en dB) no cambia de forma entre tramas consecutivas.

    Un cambio de nota sin ataque detectado (legato, distorsión) baja la correlación.
    """
    band = (freqs >= 150) & (freqs <= 2000)
    x = 10 * np.log10(power[:, band] + 1e-20)
    x = x - x.mean(axis=1, keepdims=True)
    x /= np.linalg.norm(x, axis=1, keepdims=True) + 1e-12
    return bool(np.min(np.sum(x[1:] * x[:-1], axis=1)) >= min_corr)


def modulation_depths(
    env_db: np.ndarray,
    dt: float,
    power: np.ndarray,
    freqs: np.ndarray,
    dt_frames: float,
    active: np.ndarray,
    onset_s: np.ndarray,
) -> tuple[list[float], list[float], int]:
    """(profundidad de volumen en dB, de afinación en cents) por velocidad, y nº de notas usadas."""
    total = len(env_db) * dt
    amp_acc, pitch_acc, n = np.zeros(len(MOD_RATES_HZ)), np.zeros(len(MOD_RATES_HZ)), 0
    for a, b in _segments(onset_s, total):
        e = env_db[int(a / dt) : int(b / dt)]
        i0, i1 = int(a / dt_frames), int(b / dt_frames)
        if len(e) < 20 or i1 - i0 < 12 or not active[i0:i1].all():
            continue
        if not _single_note(power[i0:i1], freqs):
            continue
        tracks = _peak_tracks(power[i0:i1], freqs)
        # Un parcial que se mueve más de 120 cents no es modulación: hay otra nota
        # dentro del tramo (ataque no detectado). Si no queda ninguno, se descarta.
        tracks = [t for t in tracks if np.ptp(t) <= 120]
        if not tracks:
            continue
        amp_acc += _sinusoid_amplitudes(e, 1 / dt) ** 2
        per_peak = np.array([_sinusoid_amplitudes(t, 1 / dt_frames) for t in tracks])
        pitch_acc += np.median(per_peak, axis=0) ** 2
        n += 1
    if n == 0:
        return [], [], 0
    return list(np.sqrt(amp_acc / n)), list(np.sqrt(pitch_acc / n)), n
