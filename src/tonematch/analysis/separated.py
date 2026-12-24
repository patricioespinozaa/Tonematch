"""Profile of a guitar separated from a song, with the uncertainty that the separation adds.

A separation model gives part of the guitar to other instruments where they are much louder,
above all to the bass in the low end (B0003). The original guitar is not available, so the
error cannot be measured. What can be measured is how much louder the rest of the song is in
each band, and that says how large the error can be.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from tonematch.analysis import spectrum
from tonematch.analysis.features import ToneProfile, analyze
from tonematch.analysis.frames import (
    HOP,
    N_FFT,
    active_mask,
    frame_rms,
    frame_signal,
    power_spectra,
)

# Part of the energy of the other instruments that can really belong to the guitar, or the
# other way round. Measured with htdemucs_6s (B0003).
LEAK = 0.03
# Bands where Bass acts, and uncertainty from which a 6 dB change is lost in them (B0003).
LOW_END_HZ = 200.0
LOW_END_LIMIT_DB = 1.5


def separation_noise_db(guitar: np.ndarray, mix: np.ndarray, sample_rate: int) -> np.ndarray:
    """Return the uncertainty, in dB per band, of a guitar separated from `mix`.

    Both are mono, at the same rate and from the same range of the song. It is close to 0 where
    the guitar dominates, 1 dB where the rest is 9 dB louder and 10 dB where it is 25 dB louder.
    """
    size = min(len(guitar), len(mix))
    frames = [frame_signal(np.asarray(y[:size], np.float64), N_FFT, HOP) for y in (guitar, mix)]
    active = active_mask(frame_rms(frames[0]))
    power = []
    for part in frames:
        spectra, freqs = power_spectra(part[active], sample_rate)
        power.append(spectrum.filterbank(freqs) @ spectra.mean(axis=0))
    own = np.maximum(power[0], 1e-20)
    rest = np.maximum(power[1] - own, 0)  # in power: no need for both to be aligned
    return 10 * np.log10(1 + LEAK * rest / own)


def analyze_separated(guitar: np.ndarray, mix: np.ndarray, sample_rate: int) -> ToneProfile:
    """Like `analyze`, for a guitar separated from `mix`. Raises `AnalysisError` too."""
    profile = analyze(guitar, sample_rate)
    noise = np.hypot(profile.curve_noise_db, separation_noise_db(guitar, mix, sample_rate))
    return replace(profile, curve_noise_db=[float(v) for v in noise])


def low_end_is_masked(profile: ToneProfile) -> bool:
    """Whether the low end is too uncertain to find a normal move of Bass in it."""
    low = np.asarray(profile.curve_noise_db)[spectrum.CENTERS_HZ <= LOW_END_HZ]
    return bool(np.median(low) > LOW_END_LIMIT_DB)
