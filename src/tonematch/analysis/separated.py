"""Uncertainty that separating a guitar from a song adds to its profile (B0003).

A separation model gives part of the guitar to other instruments where they are much louder,
above all to the bass in the low end, or leaves part of them in the guitar. The original
guitar is not available, so the error cannot be measured. What can be measured is how much
louder the rest of the song is in each band, and that says how large the error can be.
"""

from __future__ import annotations

from collections.abc import Sequence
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

# Part of the energy of the rest of the song that can be in the wrong track. Measured with
# htdemucs_6s (B0003).
LEAK = 0.02
MAX_NOISE_DB = 30.0  # from here on, the band says nothing
# Bands where Bass acts, and uncertainty from which a 6 dB change is lost in them (B0003).
LOW_END_HZ = 200.0
LOW_END_LIMIT_DB = 1.5


def separation_noise_db(guitar: np.ndarray, mix: np.ndarray, sample_rate: int) -> np.ndarray:
    """Return the uncertainty, in dB per band, of a guitar separated from `mix`.

    Both are mono, at the same rate and from the same range of the song. It is close to 0 where
    the guitar dominates, 1 dB where the rest is 10 dB louder and 3 dB where it is 14 dB louder.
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
    # What is left of the band if that part of the rest is not guitar.
    left = np.maximum(1 - LEAK * rest / own, 10 ** (-MAX_NOISE_DB / 10))
    return np.abs(10 * np.log10(left))


def analyze_separated(guitar: np.ndarray, mix: np.ndarray, sample_rate: int) -> ToneProfile:
    """Like `analyze`, for a guitar separated from `mix`. Raises `AnalysisError` too."""
    noise = separation_noise_db(guitar, mix, sample_rate)
    return replace(analyze(guitar, sample_rate), separation_noise_db=[float(v) for v in noise])


def combined_noise_db(refs: Sequence[ToneProfile]) -> np.ndarray:
    """Uncertainty of several references. An isolated guitar adds none.

    It is their median, like the curve. It does not shrink with more songs, because the model
    errs in the same direction in all of them.
    """
    nothing = np.zeros(len(spectrum.CENTERS_HZ))
    return np.median([r.separation_noise_db or nothing for r in refs], axis=0)


def low_end_is_masked(noise_db: np.ndarray) -> bool:
    """Whether the separation leaves the low end too uncertain to find a normal move of Bass."""
    return bool(np.median(noise_db[spectrum.CENTERS_HZ <= LOW_END_HZ]) > LOW_END_LIMIT_DB)
