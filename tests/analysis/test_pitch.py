import numpy as np
import pytest

from tonematch.analysis.frames import HOP, N_FFT, frame_signal
from tonematch.analysis.pitch import yin
from tonematch.evaluation.synth import midi_to_hz, pluck


@pytest.mark.parametrize("f0", [82.4, 110.0, 196.0, 440.0, 659.3])
def test_yin_finds_harmonic_tone(sr, f0):
    t = np.arange(sr) / sr
    y = sum(np.sin(2 * np.pi * f0 * k * t) / k for k in range(1, 8))
    est, quality = yin(frame_signal(y, N_FFT, HOP), sr)
    assert np.nanmedian(est) == pytest.approx(f0, rel=0.01)
    assert np.median(quality) > 0.8


def test_yin_on_plucked_string(sr):
    f0 = midi_to_hz(45)
    y = pluck(f0, 1.0, sr=sr, rng=np.random.default_rng(0))
    est, _ = yin(frame_signal(y, N_FFT, HOP), sr)
    assert np.nanmedian(est) == pytest.approx(f0, rel=0.02)


def test_noise_has_no_pitch(sr):
    y = np.random.default_rng(0).normal(size=sr)
    est, _ = yin(frame_signal(y, N_FFT, HOP), sr)
    assert np.isnan(est).mean() > 0.8
