"""Señales sintéticas: los tests nunca usan audio con derechos de autor."""

import numpy as np
import pytest

SR = 44_100


def guitar_like(
    f0: float = 110.0,
    seconds: float = 2.0,
    brightness: float = 1.0,
    drive: float = 0.0,
    seed: int = 0,
) -> np.ndarray:
    """Serie armónica con caída 1/n**(1/brightness), notas con ataque y decaimiento.

    `brightness` > 1 -> más armónicos agudos. `drive` > 0 -> saturación con tanh.
    """
    rng = np.random.default_rng(seed)
    t = np.arange(int(SR * seconds)) / SR
    y = np.zeros_like(t)
    for n in range(1, 40):
        if f0 * n > SR / 2:
            break
        y += np.sin(2 * np.pi * f0 * n * t + rng.uniform(0, 2 * np.pi)) / n ** (1 / brightness)
    envelope = np.exp(-3 * (t % 0.5))  # una "nota" cada 0,5 s
    y *= envelope
    if drive > 0:
        y = np.tanh(drive * y / np.abs(y).max())
    return (0.5 * y / np.abs(y).max()).astype(np.float32)


def chord_like(brightness: float = 1.0, drive: float = 0.0) -> np.ndarray:
    """Acorde de quinta + octava (A2-E3-A3). Con varias notas la distorsión genera
    intermodulación, que es lo que mide `spectral_flatness`. Con una nota sola no
    sube: ver F0001, sección 13."""
    y = sum(
        guitar_like(f0, brightness=brightness, seed=i) for i, f0 in enumerate((110.0, 164.8, 220.4))
    )
    if drive > 0:
        y = np.tanh(drive * y / np.abs(y).max())
    return (0.5 * y / np.abs(y).max()).astype(np.float32)


@pytest.fixture
def sr() -> int:
    return SR
