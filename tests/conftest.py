"""Synthetic signals: the tests never use copyrighted audio."""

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
    """Harmonic series with 1/n**(1/brightness) rolloff, notes with attack and decay.

    `brightness` > 1 -> more high harmonics. `drive` > 0 -> saturation with tanh.
    """
    rng = np.random.default_rng(seed)
    t = np.arange(int(SR * seconds)) / SR
    y = np.zeros_like(t)
    for n in range(1, 40):
        if f0 * n > SR / 2:
            break
        y += np.sin(2 * np.pi * f0 * n * t + rng.uniform(0, 2 * np.pi)) / n ** (1 / brightness)
    envelope = np.exp(-3 * (t % 0.5))  # one "note" every 0.5 s
    y *= envelope
    if drive > 0:
        y = np.tanh(drive * y / np.abs(y).max())
    return (0.5 * y / np.abs(y).max()).astype(np.float32)


def chord_like(brightness: float = 1.0, drive: float = 0.0) -> np.ndarray:
    """Fifth + octave chord (A2-E3-A3). With several notes, distortion generates
    intermodulation, which is what `spectral_flatness` measures. With a single note it does not
    rise: see F0001, section 13."""
    y = sum(
        guitar_like(f0, brightness=brightness, seed=i) for i, f0 in enumerate((110.0, 164.8, 220.4))
    )
    if drive > 0:
        y = np.tanh(drive * y / np.abs(y).max())
    return (0.5 * y / np.abs(y).max()).astype(np.float32)


@pytest.fixture
def sr() -> int:
    return SR
