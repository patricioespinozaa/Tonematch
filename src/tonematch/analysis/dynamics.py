"""Dinámica a nivel de nota: ataque, sustain y caída tardía (reverb).

Separa causas que antes se mezclaban en el factor de cresta:
- La compresión suaviza el ataque y reduce el rango de nivel.
- La distorsión y la compresión alargan el sustain (caída de 0 a −10 dB).
- La reverb alarga la caída tardía (de −15 a −35 dB), que da un RT60 estimado.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np

from tonematch.analysis.frames import frame_signal

ENV_WIN_S = 0.010
ENV_HOP_S = 0.0025
ONSET_RISE_DB = 6.0
ONSET_LAG_S = 0.02
MIN_GAP_S = 0.08
FLOOR_DB = 40.0  # por debajo del máximo, se ignora
MIN_DRY_GAPS = 3  # silencios secos necesarios para afirmar que la toma no tiene reverb


@dataclass(frozen=True)
class Dynamics:
    level_range_db: float | None  # p95 − p10 del nivel a corto plazo
    attack_ms: float | None  # mediana de subida hasta −3 dB del pico
    sustain_decay_db_s: float | None  # caída de 0 a −10 dB (menor = más sustain)
    late_decay_db_s: float | None  # caída de la cola entre notas (menor = más reverb)
    notes: int
    late_notes: int
    dry_gaps: int = 0  # silencios entre notas sin cola audible

    @property
    def reverb_s(self) -> float | None:
        """RT60 estimado de la cola; 0 si predominan los silencios secos; None si no se puede medir.

        Una reverb deja cola en casi todas las notas. Si hay al menos tantos silencios
        secos como colas, esas colas son notas mal apagadas o ruido, no reverb.
        """
        if self.dry_gaps >= max(MIN_DRY_GAPS, self.late_notes):
            return 0.0
        if self.late_decay_db_s:
            return 60.0 / self.late_decay_db_s
        return None

    def to_dict(self) -> dict:
        d = asdict(self)
        d["reverb_s"] = self.reverb_s
        return d


def envelope_db(y: np.ndarray, sample_rate: int) -> tuple[np.ndarray, float]:
    win = max(int(ENV_WIN_S * sample_rate), 8)
    hop = max(int(ENV_HOP_S * sample_rate), 1)
    frames = frame_signal(np.asarray(y, dtype=np.float64), win, hop)
    rms = np.sqrt(np.mean(frames**2, axis=1))
    return 20 * np.log10(rms + 1e-9), hop / sample_rate


def onsets(env: np.ndarray, dt: float) -> np.ndarray:
    lag = max(int(ONSET_LAG_S / dt), 1)
    rise = np.zeros_like(env)
    rise[lag:] = env[lag:] - env[:-lag]
    loud = env > env.max() - 35
    cand = np.flatnonzero((rise > ONSET_RISE_DB) & loud)
    if not len(cand):
        return cand
    gap = int(MIN_GAP_S / dt)
    picked = []
    group = [cand[0]]
    for c in cand[1:]:
        if c - group[-1] <= gap:
            group.append(c)
        else:
            picked.append(group[int(np.argmax(rise[group]))])
            group = [c]
    picked.append(group[int(np.argmax(rise[group]))])
    return np.array(picked)


def _slope(t: np.ndarray, v: np.ndarray) -> float:
    return float(np.polyfit(t, v, 1)[0])


def analyze_dynamics(y: np.ndarray, sample_rate: int) -> tuple[Dynamics, np.ndarray]:
    """Dinámica y tiempos de ataque de las notas (s)."""
    env, dt = envelope_db(y, sample_rate)
    top = env.max()
    active = env > top - FLOOR_DB
    level_range = (
        float(np.percentile(env[active], 95) - np.percentile(env[active], 10))
        if active.sum() > 20
        else None
    )

    on = onsets(env, dt)
    attacks, sustains, lates = [], [], []
    dry = 0
    for i, o in enumerate(on):
        end = (on[i + 1] - int(0.01 / dt)) if i + 1 < len(on) else len(env)
        look = min(o + int(0.06 / dt), end)
        if look <= o:
            continue
        peak = o + int(np.argmax(env[o:look]))
        start = max(o - int(0.03 / dt), 0)
        base = start + int(np.argmin(env[start : o + 1]))
        reach = np.flatnonzero(env[base : peak + 1] >= env[peak] - 3)
        if len(reach):
            attacks.append((base + reach[0] - base) * dt * 1000)
        rel = env[peak:end] - env[peak]
        if len(rel) < 4:
            continue
        t = np.arange(len(rel)) * dt
        below10 = np.flatnonzero(rel < -10)
        upper_end = below10[0] if len(below10) else len(rel)
        if upper_end * dt >= 0.08:
            sustains.append(-_slope(t[:upper_end], rel[:upper_end]))
        # Cola: tramo final del segmento por debajo de −10 dB del pico.
        tail = np.flatnonzero((rel <= -10) & (env[peak:end] > top - FLOOR_DB))
        if len(tail) >= 2 and (tail[-1] - tail[0]) * dt >= 0.1:
            run = tail[tail >= tail[0]]
            span = rel[run[0]] - rel[run[-1]]
            if span >= 4:
                slope = -_slope(t[run], rel[run])
                if slope > 0:
                    lates.append(slope)
        elif len(rel) * dt >= 0.15 and np.any(env[peak:end] <= top - FLOOR_DB):
            # Llega al piso: si cae de −10 dB al piso en menos de 60 ms, es un silencio seco.
            hit10 = np.flatnonzero(rel <= -10)
            floor = np.flatnonzero(env[peak:end] <= top - FLOOR_DB)
            if len(hit10) and len(floor) and (floor[0] - hit10[0]) * dt <= 0.06:
                dry += 1

    def med(v, minimum):
        return float(np.median(v)) if len(v) >= minimum else None

    return Dynamics(
        level_range_db=level_range,
        attack_ms=med(attacks, 3),
        sustain_decay_db_s=med([s for s in sustains if s > 0], 3),
        late_decay_db_s=med(lates, 3),
        notes=len(on),
        late_notes=len(lates),
        dry_gaps=dry,
    ), on * dt
