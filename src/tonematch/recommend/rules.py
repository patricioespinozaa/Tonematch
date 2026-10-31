"""Traduce un `ToneDiff` en sugerencias sobre controles genéricos de amplificador.

Es una heurística deliberadamente simple y explicable (ver docs/adr/ADR-0002).
Los umbrales y la conversión dB -> perilla son valores iniciales a calibrar con
grabaciones reales (F0001, sección 11). El mapeo a parámetros concretos del
G1X Four llega con el catálogo (F0002).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import log2

from tonematch.analysis.compare import ToneDiff

# Control genérico que corrige cada banda.
BAND_CONTROL = {
    "low": "Bass",
    "low_mid": "Bass / Middle (graves-medios)",
    "mid": "Middle",
    "high_mid": "Treble",
    "presence": "Presence (o Treble si el amp no tiene Presence)",
}

# Nombre legible de cada banda para los mensajes.
BAND_LABEL = {
    "low": "los graves (80–250 Hz)",
    "low_mid": "los graves-medios (250–800 Hz)",
    "mid": "los medios (0,8–2 kHz)",
    "high_mid": "los medios-agudos (2–5 kHz)",
    "presence": "la presencia (5–10 kHz)",
}

BAND_THRESHOLD_DB = 2.0  # por debajo de esto no se sugiere nada
DB_PER_KNOB_STEP = 1.5  # ~1,5 dB por cada 10 puntos en una perilla 0-100 (a calibrar)
CREST_THRESHOLD_DB = 2.0
FLATNESS_UP = 1.3
FLATNESS_DOWN = 1 / 1.3


@dataclass(frozen=True)
class Suggestion:
    control: str
    action: str  # "subir" | "bajar"
    knob_delta: int | None  # puntos sugeridos en escala 0-100 (None = cualitativo)
    reason: str
    priority: int  # 1 = mayor diferencia, aplicar primero

    def to_dict(self) -> dict:
        return asdict(self)


def _n(x: float, digits: int = 1) -> str:
    """Número con coma decimal, como se escribe en español."""
    return f"{x:.{digits}f}".replace(".", ",")


def _knob_delta(db: float) -> int:
    steps = round(abs(db) / DB_PER_KNOB_STEP)
    return int(min(max(steps, 1), 4) * 10)  # entre 10 y 40 puntos por iteración


def suggest(diff: ToneDiff) -> list[Suggestion]:
    raw: list[tuple[float, Suggestion]] = []

    for band, db in diff.band_db.items():
        if abs(db) < BAND_THRESHOLD_DB:
            continue
        action = "subir" if db > 0 else "bajar"
        raw.append(
            (
                abs(db),
                Suggestion(
                    control=BAND_CONTROL[band],
                    action=action,
                    knob_delta=_knob_delta(db),
                    reason=(
                        f"A tu grabación le faltan {_n(db)} dB en {BAND_LABEL[band]}."
                        if db > 0
                        else f"Tienes {_n(-db)} dB de más en {BAND_LABEL[band]}."
                    ),
                    priority=0,
                ),
            )
        )

    # La saturación cambia todo el espectro, así que el Gain va siempre primero:
    # ecualizar antes de igualar la distorsión es trabajo perdido.
    if diff.flatness_ratio >= FLATNESS_UP or diff.flatness_ratio <= FLATNESS_DOWN:
        more = diff.flatness_ratio > 1
        steps = min(max(round(abs(log2(diff.flatness_ratio)) / 1.5), 1), 4)
        raw.append(
            (
                float("inf"),
                Suggestion(
                    "Gain",
                    "subir" if more else "bajar",
                    steps * 10,
                    f"La referencia suena más {'saturada' if more else 'limpia'} "
                    f"(planitud x{_n(diff.flatness_ratio, 2)}). Ajusta esto primero y vuelve a "
                    "comparar antes de tocar la ecualización.",
                    0,
                ),
            )
        )

    if diff.crest_db <= -CREST_THRESHOLD_DB:
        raw.append(
            (
                abs(diff.crest_db),
                Suggestion(
                    "Compresor (Sustain/Ratio) o Gain",
                    "subir",
                    None,
                    f"La referencia es {_n(abs(diff.crest_db))} dB más comprimida (factor de cresta).",
                    0,
                ),
            )
        )
    elif diff.crest_db >= CREST_THRESHOLD_DB:
        raw.append(
            (
                diff.crest_db,
                Suggestion(
                    "Compresor (Sustain/Ratio)",
                    "bajar",
                    None,
                    f"La referencia tiene {_n(diff.crest_db)} dB más dinámica (factor de cresta).",
                    0,
                ),
            )
        )

    raw.sort(key=lambda t: t[0], reverse=True)
    return [
        Suggestion(s.control, s.action, s.knob_delta, s.reason, priority=i + 1)
        for i, (_, s) in enumerate(raw)
    ]
