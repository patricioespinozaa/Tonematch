"""Harmonic measurements to estimate saturation (works with single notes).

- Harmonic richness: level of harmonics 4–12 relative to 1–2. Distortion raises it a lot;
  EQ also does a little, so the engine subtracts the part explained by the EQ fit
  (`expected_richness_change`).
- Inharmonicity: energy between harmonics relative to the harmonic energy. It rises with
  the intermodulation of distortion (especially in chords) and with noise.
"""

from __future__ import annotations

import numpy as np

MAX_FREQ = 8000.0
LOW_HARMONICS = (1, 2)
HIGH_HARMONICS = tuple(range(4, 13))


def harmonic_measures(
    power: np.ndarray, freqs: np.ndarray, f0: np.ndarray
) -> tuple[float | None, float | None, int]:
    """Median of (richness dB, inharmonicity dB) over frames with pitch, and how many there were."""
    df = freqs[1] - freqs[0]
    richness, inharmonic = [], []
    for spec, f in zip(power, f0):
        if not np.isfinite(f) or f * 6 > MAX_FREQ:
            continue
        k_max = int(MAX_FREQ // f)
        harm_mask = np.zeros(len(freqs), dtype=bool)
        levels = {}
        for k in range(1, k_max + 1):
            fk = k * f
            half = max(3 * df, 0.03 * fk)
            sel = (freqs >= fk - half) & (freqs <= fk + half)
            if not sel.any():
                continue
            harm_mask |= sel
            levels[k] = spec[sel].max()
        lo = [levels[k] for k in LOW_HARMONICS if k in levels]
        hi = [levels[k] for k in HIGH_HARMONICS if k in levels]
        if len(lo) == 2 and len(hi) >= 3:
            richness.append(10 * np.log10((np.mean(hi) + 1e-20) / (np.mean(lo) + 1e-20)))
        span = (freqs >= 0.5 * f) & (freqs <= k_max * f)
        harm = spec[span & harm_mask].sum()
        other = spec[span & ~harm_mask].sum()
        if harm > 0:
            inharmonic.append(10 * np.log10((other + 1e-20) / harm))
    n = len(richness)
    return (
        float(np.median(richness)) if n >= 5 else None,
        float(np.median(inharmonic)) if len(inharmonic) >= 5 else None,
        n,
    )
