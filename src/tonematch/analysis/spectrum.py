"""Third-octave spectral curve, robust to peaks and with a noise estimate.

- Overlapping triangular filters on a logarithmic scale (like a smooth third-octave bank):
  an envelope that does not depend on which exact notes sound.
- Median in dB per band over the active frames: loud notes and remains of other instruments
  do not dominate the average.
- Measurement noise per band: spread between time blocks of the same recording. It feeds
  the adaptive threshold (F0009 §7).
"""

from __future__ import annotations

import numpy as np

CENTERS_HZ = np.array(
    [
        100,
        125,
        160,
        200,
        250,
        315,
        400,
        500,
        630,
        800,
        1000,
        1250,
        1600,
        2000,
        2500,
        3150,
        4000,
        5000,
        6300,
        8000,
    ],
    dtype=float,
)

# Weight of each band in comparisons and fits: lower at the ends, where the register
# played, separation artifacts and MP3 compression matter more.
FREQ_WEIGHT = np.interp(
    np.log2(CENTERS_HZ), np.log2([100, 160, 4000, 6300, 8000]), [0.5, 1.0, 1.0, 0.5, 0.3]
)

MIN_NOISE_DB = 0.5  # floor of the measurement noise per band
N_BLOCKS = 4


def filterbank(freqs: np.ndarray) -> np.ndarray:
    logf = np.log2(np.maximum(freqs, 1e-9))
    logc = np.log2(CENTERS_HZ)
    step = np.log2(2 ** (1 / 3))
    lows = np.concatenate([[logc[0] - step], logc[:-1]])
    highs = np.concatenate([logc[1:], [logc[-1] + step]])
    bank = np.zeros((len(CENTERS_HZ), len(freqs)))
    for i, (lo, c, hi) in enumerate(zip(lows, logc, highs)):
        rise = (logf - lo) / (c - lo)
        fall = (hi - logf) / (hi - c)
        bank[i] = np.clip(np.minimum(rise, fall), 0, None)
        bank[i] /= max(bank[i].sum(), 1e-12)
    return bank


def band_db(power: np.ndarray, bank: np.ndarray) -> np.ndarray:
    """dB per band and per frame: (frames, bands).

    The floor is relative to each frame (−120 dB): an empty band does not break the volume
    invariance.
    """
    bands = power @ bank.T
    floor = np.maximum(bands.max(axis=1, keepdims=True), 1e-30) * 1e-12
    return 10 * np.log10(bands + floor)


def normalize(curve: np.ndarray) -> np.ndarray:
    """Subtract the weighted mean: the curve describes shape, not volume."""
    return curve - np.average(curve, weights=FREQ_WEIGHT)


def spectral_curve(frames_db: np.ndarray, notes: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Curve (normalized median) and measurement noise per band.

    The noise is the larger of two estimators: spread between time blocks, and spread between
    frames divided by the square root of the effective number of notes (frames of the same note
    are not independent).
    """
    curve = normalize(np.median(frames_db, axis=0))
    normed = frames_db - np.average(frames_db, axis=1, weights=FREQ_WEIGHT)[:, None]
    n_eff = float(np.clip(notes, 3, max(len(frames_db) / 3, 3)))
    # 0.5: calibrated with different takes of the same patch (evaluation, same_tone_* cases).
    frame_noise = 0.5 * normed.std(axis=0) / np.sqrt(n_eff)
    blocks = [b for b in np.array_split(frames_db, N_BLOCKS) if len(b) >= 5]
    if len(blocks) >= 3:
        per_block = np.array([normalize(np.median(b, axis=0)) for b in blocks])
        noise = per_block.std(axis=0, ddof=1) / np.sqrt(len(blocks))
    else:
        noise = np.full(len(CENTERS_HZ), 1.0)
    return curve, np.maximum(np.maximum(noise, frame_noise), MIN_NOISE_DB)
