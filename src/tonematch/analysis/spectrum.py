"""Curva espectral en tercios de octava, robusta a picos y con estimación de ruido.

- Filtros triangulares solapados en escala logarítmica (como un banco de tercios
  de octava suave): una envolvente que no depende de qué notas exactas suenan.
- Mediana en dB por banda sobre las tramas activas: las notas fuertes y los
  restos de otros instrumentos no dominan el promedio.
- Ruido de medida por banda: dispersión entre bloques de tiempo de la misma
  grabación. Alimenta el umbral adaptativo (F0009 §7).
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

# Peso de cada banda en comparaciones y ajustes: menos en los extremos, donde
# el registro tocado, los artefactos de separación y la compresión MP3 pesan más.
FREQ_WEIGHT = np.interp(
    np.log2(CENTERS_HZ), np.log2([100, 160, 4000, 6300, 8000]), [0.5, 1.0, 1.0, 0.5, 0.3]
)

MIN_NOISE_DB = 0.5  # piso del ruido de medida por banda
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
    """dB por banda y por trama: (tramas, bandas).

    El piso es relativo a cada trama (−120 dB): una banda vacía no rompe la
    invariancia al volumen.
    """
    bands = power @ bank.T
    floor = np.maximum(bands.max(axis=1, keepdims=True), 1e-30) * 1e-12
    return 10 * np.log10(bands + floor)


def normalize(curve: np.ndarray) -> np.ndarray:
    """Resta la media ponderada: la curva describe forma, no volumen."""
    return curve - np.average(curve, weights=FREQ_WEIGHT)


def spectral_curve(frames_db: np.ndarray, notes: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Curva (mediana normalizada) y ruido de medida por banda.

    El ruido es el mayor de dos estimadores: dispersión entre bloques de tiempo
    y dispersión entre tramas dividida por la raíz del número efectivo de notas
    (las tramas de una misma nota no son independientes).
    """
    curve = normalize(np.median(frames_db, axis=0))
    normed = frames_db - np.average(frames_db, axis=1, weights=FREQ_WEIGHT)[:, None]
    n_eff = float(np.clip(notes, 3, max(len(frames_db) / 3, 3)))
    # 0,5: calibrado con tomas distintas del mismo patch (evaluación, caso same_tone_*).
    frame_noise = 0.5 * normed.std(axis=0) / np.sqrt(n_eff)
    blocks = [b for b in np.array_split(frames_db, N_BLOCKS) if len(b) >= 5]
    if len(blocks) >= 3:
        per_block = np.array([normalize(np.median(b, axis=0)) for b in blocks])
        noise = per_block.std(axis=0, ddof=1) / np.sqrt(len(blocks))
    else:
        noise = np.full(len(CENTERS_HZ), 1.0)
    return curve, np.maximum(np.maximum(noise, frame_noise), MIN_NOISE_DB)
