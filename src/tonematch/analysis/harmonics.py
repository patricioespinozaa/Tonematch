"""Medidas armónicas para estimar saturación (funciona con notas sueltas).

- Riqueza armónica: nivel de los armónicos 4–12 respecto de los 1–2. La
  distorsión la sube mucho; la ecualización también un poco, por eso el motor
  descuenta la parte que explica el ajuste de EQ (`expected_richness_change`).
- Inarmonicidad: energía entre armónicos respecto de la armónica. Sube con la
  intermodulación de la distorsión (sobre todo en acordes) y con el ruido.
"""

from __future__ import annotations

import numpy as np

MAX_FREQ = 8000.0
LOW_HARMONICS = (1, 2)
HIGH_HARMONICS = tuple(range(4, 13))


def harmonic_measures(
    power: np.ndarray, freqs: np.ndarray, f0: np.ndarray
) -> tuple[float | None, float | None, int]:
    """Mediana de (riqueza dB, inarmonicidad dB) sobre tramas con altura, y cuántas hubo."""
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
