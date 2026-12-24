"""Suggestion engine v2 (F0009): from a `ToneDiff` to concrete changes.

Decision order:
1. Saturation (Gain): clipping lowers the crest factor and lengthens the sustain. It goes
   first because it changes the whole spectrum.
2. Compression: narrower level range and more sustain, without clipping (the crest does not
   drop: the compressor's attack lets the peaks through).
3. EQ: least-squares fit with models of each knob and an adaptive threshold (only moves
   larger than 2 standard errors).
4. Graphic EQ: what the knobs cannot correct (residual).
5. Effects: reverb, delay and modulation.

The constants in this section are validated with `tonematch evaluate`; changing them
requires recording the result in docs/features/F0009 §11.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from math import log2

import numpy as np

from tonematch.analysis.compare import ToneDiff
from tonematch.analysis.spectrum import CENTERS_HZ
from tonematch.recommend.calibration import Calibration
from tonematch.recommend.eq_model import CONTROL_LABEL, CONTROLS, EqFit, fit_eq

# Saturation / compression
CLIP_CREST_DB = 4.0  # crest change that indicates more/less clipping
CLIP_CREST_ALONE_DB = 6.0  # without another clue to confirm it
SUSTAIN_LOG2 = 0.7  # sustain change (log2 of the decay ratio)
INHARMONIC_DB = 3.0
COMP_RANGE_DB = 2.5
COMP_SUSTAIN_LOG2 = 1.0
# EQ
MIN_POINTS = 10
SIGNIFICANCE = 2.0  # moves > 2 standard errors
SIGNIFICANCE_MISMATCH = 4.0  # if played in another register, require much more
STEP_POINTS = 5
MAX_STEP_POINTS = 40  # limit per iteration
# Graphic EQ
GRAPHIC_MIN_DB = 3.0
GRAPHIC_SIGMAS = 3.5
GRAPHIC_MIN_WEIGHT = 0.5
GRAPHIC_MAX = 2
# Effects
REVERB_RATIO = 1.4
REVERB_MIN_S = 0.4
DELAY_MIN_STRENGTH = 0.25
DELAY_MIN_REF = 0.3
TREMOLO_MIN_DB = 1.5
PITCH_MOD_MIN_CENTS = 6.0
TIME_FX_SIGMA_FACTOR = (
    1.5  # with different delay/reverb/modulation, the effect contaminates the curve
)


@dataclass(frozen=True)
class Suggestion:
    control: str  # visible name
    action: str  # "subir" (raise) | "bajar" (lower)
    knob_delta: int | None  # points (0-100) if it is a knob
    reason: str
    priority: int
    control_id: str = ""  # bass, middle, treble, presence, gain, compressor, graphic_eq, reverb, delay, modulation
    category: str = "eq"  # drive · dynamics · eq · graphic_eq · effect
    value: str | None = None  # e.g. "≈ 375 ms" or "+4 dB en 1,6 kHz"
    value_num: float | None = None
    value_db: float | None = None  # graphic EQ only: signed dB at value_num Hz
    confidence: str = "media"  # alta (high) · media (medium) · baja (low)
    after_gain: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Recommendation:
    suggestions: list[Suggestion]
    fit: EqFit
    character: dict = field(default_factory=dict)
    effects: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _n(x: float, digits: int = 1) -> str:
    """Number with a decimal comma, as written in Spanish."""
    return f"{x:.{digits}f}".replace(".", ",")


def _hz(f: float) -> str:
    return f"{_n(f / 1000, 1 if f % 1000 else 0)} kHz" if f >= 1000 else f"{f:.0f} Hz"


def _steps(value: float, unit: float) -> int:
    return int(np.clip(round(abs(value) / unit), 1, 4) * 10)


# ---------------------------------------------------------------- saturation and dynamics


def _drive(diff: ToneDiff) -> tuple[Suggestion | None, dict]:
    c = diff.crest_db
    s = log2(diff.sustain_ratio) if diff.sustain_ratio else None
    inh = diff.inharmonic_db
    r = diff.level_range_db
    up_support = (s is not None and s <= -SUSTAIN_LOG2) or (
        inh is not None and inh >= INHARMONIC_DB
    )
    down_support = (s is not None and s >= SUSTAIN_LOG2) or (
        inh is not None and inh <= -INHARMONIC_DB
    )
    info = {
        "crest_change_db": round(c, 2),
        "sustain_change_log2": None if s is None else round(s, 2),
        "inharmonic_change_db": None if inh is None else round(inh, 2),
        "level_range_change_db": None if r is None else round(r, 2),
        "verdict": "similar",
    }

    if c <= -CLIP_CREST_DB and (up_support or c <= -CLIP_CREST_ALONE_DB):
        info["verdict"] = "más saturada"
        conf = "alta" if up_support and c <= -CLIP_CREST_ALONE_DB else "media"
        return Suggestion(
            "Gain",
            "subir",
            _steps(c, CLIP_CREST_DB),
            f"La referencia está más saturada: sus picos están {_n(-c)} dB más recortados"
            + (" y sus notas sostienen más" if s is not None and s <= -SUSTAIN_LOG2 else "")
            + ". Ajusta esto primero: la distorsión cambia todo el balance de frecuencias.",
            0,
            "gain",
            "drive",
            confidence=conf,
        ), info
    if c >= CLIP_CREST_DB and (down_support or c >= CLIP_CREST_ALONE_DB) and (r is None or r >= 0):
        info["verdict"] = "más limpia"
        conf = "alta" if down_support and c >= CLIP_CREST_ALONE_DB else "media"
        return Suggestion(
            "Gain",
            "bajar",
            _steps(c, CLIP_CREST_DB),
            f"La referencia está más limpia: conserva {_n(c)} dB más de picos (menos recorte). "
            "Ajusta esto primero: la distorsión cambia todo el balance de frecuencias.",
            0,
            "gain",
            "drive",
            confidence=conf,
        ), info
    return None, info


def _compressor(diff: ToneDiff, drive: Suggestion | None) -> Suggestion | None:
    r = diff.level_range_db
    s = log2(diff.sustain_ratio) if diff.sustain_ratio else None
    if r is None or s is None:
        return None
    if r <= -COMP_RANGE_DB and s <= -COMP_SUSTAIN_LOG2 and not (drive and drive.action == "subir"):
        return Suggestion(
            "Compresor",
            "subir",
            None,
            f"La referencia está más comprimida: su nivel varía {_n(-r)} dB menos y las notas "
            "sostienen más, sin más recorte. Sube Sustain/Ratio o agrega un compresor.",
            0,
            "compressor",
            "dynamics",
            value="más sustain",
            confidence="media",
        )
    if r >= COMP_RANGE_DB and s >= COMP_SUSTAIN_LOG2 and not (drive and drive.action == "bajar"):
        return Suggestion(
            "Compresor",
            "bajar",
            None,
            f"La referencia es más dinámica: su nivel varía {_n(r)} dB más y las notas caen antes. "
            "Baja Sustain/Ratio o quita el compresor.",
            0,
            "compressor",
            "dynamics",
            value="menos sustain",
            confidence="media",
        )
    return None


# ---------------------------------------------------------------- equalization


def _eq(
    fit: EqFit,
    scales: dict[str, float],
    after_gain: bool,
    significance: float = SIGNIFICANCE,
    low_end_masked: bool = False,
) -> list[tuple[float, Suggestion]]:
    out = []
    for c in CONTROLS:
        x, se = fit.points[c], fit.stderr[c]
        if abs(x) < MIN_POINTS or abs(x) < significance * se:
            continue
        pts = int(min(round(abs(x) / STEP_POINTS) * STEP_POINTS, MAX_STEP_POINTS))
        if pts < MIN_POINTS:
            continue
        db = scales[c] * x / 10
        conf = (
            "alta"
            if abs(x) >= 3 * se and not after_gain
            else ("media" if not after_gain else "baja")
        )
        if c == "bass" and low_end_masked:
            conf = "baja"
        reason = (
            f"Explica ~{_n(abs(db))} dB {'de menos' if x > 0 else 'de más'} en la zona de "
            f"{CONTROL_LABEL[c]} ({_ZONE[c]})."
        )
        if after_gain:
            reason += " Revísalo después de ajustar el Gain."
        out.append(
            (
                abs(db),
                Suggestion(
                    CONTROL_LABEL[c],
                    "subir" if x > 0 else "bajar",
                    pts,
                    reason,
                    0,
                    c,
                    "eq",
                    confidence=conf,
                    after_gain=after_gain,
                ),
            )
        )
    return out


_COVERED = "los otros instrumentos de la canción tapan los graves de la guitarra."
_UNKNOWN_BASS = (
    f"No se puede saber si necesitas mover Bass: {_COVERED} Ajústalo de oído o compara solo "
    "con una guitarra aislada."
)
_MASKED_BASS = f"El cambio de Bass es poco fiable: {_COVERED} Confírmalo de oído."

_ZONE = {
    "bass": "graves, < 250 Hz",
    "middle": "medios, 400 Hz–1,2 kHz",
    "treble": "agudos, > 2 kHz",
    "presence": "presencia, > 4 kHz",
}


def _graphic_eq(diff: ToneDiff, fit: EqFit) -> list[tuple[float, Suggestion]]:
    r = np.array(fit.residual_db)
    sig = np.array(diff.curve_sigma_db)
    w = np.array(diff.curve_weight)
    ok = (w >= GRAPHIC_MIN_WEIGHT) & (np.abs(r) >= np.maximum(GRAPHIC_MIN_DB, GRAPHIC_SIGMAS * sig))
    picks: list[int] = []
    for i in np.argsort(-np.abs(r)):
        if not ok[i]:
            continue
        if any(abs(i - j) <= 1 for j in picks):  # neighboring bands = the same zone
            continue
        picks.append(int(i))
        if len(picks) == GRAPHIC_MAX:
            break
    out = []
    for i in picks:
        v, f = float(r[i]), float(CENTERS_HZ[i])
        out.append(
            (
                abs(v) * 0.8,
                Suggestion(
                    "EQ gráfico",
                    "subir" if v > 0 else "bajar",
                    None,
                    f"Queda una diferencia de {_n(abs(v))} dB alrededor de {_hz(f)} que las perillas del "
                    "amplificador no corrigen. Usa un EQ gráfico o paramétrico en esa banda.",
                    0,
                    "graphic_eq",
                    "graphic_eq",
                    value=f"{'+' if v > 0 else '−'}{_n(abs(v))} dB en {_hz(f)}",
                    value_num=f,
                    value_db=round(v, 1),
                    confidence="media",
                ),
            )
        )
    return out


# ---------------------------------------------------------------- effects


def _effects(diff: ToneDiff) -> tuple[list[Suggestion], dict, list[str]]:
    out: list[Suggestion] = []
    notes: list[str] = []
    rm, rr = diff.reverb_mine_s, diff.reverb_ref_s
    info = {
        "reverb": {"mine_s": rm, "reference_s": rr, "verdict": "sin medir"},
        "delay": {
            "ms": round(diff.delay_ms or 0),
            "strength": round(diff.delay_strength, 2),
            "verdict": "similar",
        },
        "modulation": {"measured": diff.modulation_measured, "verdict": "sin medir"},
    }

    if rm is not None and rr is not None:
        info["reverb"]["verdict"] = "similar"
        if rr >= max(REVERB_MIN_S, REVERB_RATIO * rm + 0.2):
            info["reverb"]["verdict"] = "más reverb"
            out.append(
                Suggestion(
                    "Reverb",
                    "subir",
                    None,
                    f"La cola entre notas de la referencia dura ~{_n(rr)} s"
                    + (" y la tuya es seca." if rm == 0 else f" y la tuya ~{_n(rm)} s.")
                    + " Sube Decay/Mix o agrega una reverb (hall o plate si es larga).",
                    0,
                    "reverb",
                    "effect",
                    value=f"decay ≈ {_n(rr)} s",
                    value_num=rr,
                )
            )
        elif rm >= max(REVERB_MIN_S, REVERB_RATIO * rr + 0.2):
            info["reverb"]["verdict"] = "menos reverb"
            out.append(
                Suggestion(
                    "Reverb",
                    "bajar",
                    None,
                    f"Tu cola entre notas dura ~{_n(rm)} s y la de la referencia "
                    + ("es seca." if rr == 0 else f"~{_n(rr)} s.")
                    + " Baja Decay/Mix.",
                    0,
                    "reverb",
                    "effect",
                    value=f"decay ≈ {_n(rr)} s",
                    value_num=rr,
                )
            )
    else:
        notes.append(
            "No se pudo medir la reverb: hacen falta pausas entre notas (staccato o finales de frase)."
        )

    if diff.delay_strength >= DELAY_MIN_STRENGTH and diff.delay_ref_level >= DELAY_MIN_REF:
        info["delay"]["verdict"] = "más delay"
        ms = diff.delay_ms
        out.append(
            Suggestion(
                "Delay",
                "subir",
                None,
                f"La referencia repite cada nota a los ~{ms:.0f} ms y tu toma no. Agrega un delay con ese "
                "tiempo (o el subdivisión del tempo más cercana).",
                0,
                "delay",
                "effect",
                value=f"≈ {ms:.0f} ms",
                value_num=ms,
                confidence="alta" if diff.delay_strength >= 2 * DELAY_MIN_STRENGTH else "media",
            )
        )

    if diff.modulation_measured:
        info["modulation"].update(
            {
                "tremolo_hz": diff.tremolo_hz,
                "tremolo_db": round(diff.tremolo_db, 2),
                "pitch_hz": diff.pitch_mod_hz,
                "pitch_cents": round(diff.pitch_mod_cents, 1),
                "verdict": "similar",
            }
        )
        if diff.tremolo_db >= TREMOLO_MIN_DB:
            info["modulation"]["verdict"] = "trémolo"
            out.append(
                Suggestion(
                    "Trémolo",
                    "subir",
                    None,
                    f"El volumen de la referencia oscila ±{_n(diff.tremolo_db)} dB a ~{_n(diff.tremolo_hz, 2)} Hz "
                    "dentro de las notas largas.",
                    0,
                    "modulation",
                    "effect",
                    value=f"≈ {_n(diff.tremolo_hz, 2)} Hz",
                    value_num=diff.tremolo_hz,
                )
            )
        elif diff.pitch_mod_cents >= PITCH_MOD_MIN_CENTS:
            info["modulation"]["verdict"] = "chorus / vibrato"
            out.append(
                Suggestion(
                    "Chorus",
                    "subir",
                    None,
                    f"La afinación de las notas largas de la referencia ondula ±{_n(diff.pitch_mod_cents, 0)} cents: "
                    "típico de un chorus (o vibrato si suena desafinado). Prueba un chorus suave; la velocidad "
                    "medida es aproximada.",
                    0,
                    "modulation",
                    "effect",
                    value=f"≈ {_n(diff.pitch_mod_hz, 2)} Hz",
                    value_num=diff.pitch_mod_hz,
                    confidence="baja",
                )
            )
        elif diff.tremolo_db <= -TREMOLO_MIN_DB or diff.pitch_mod_cents <= -PITCH_MOD_MIN_CENTS:
            info["modulation"]["verdict"] = "menos modulación"
            out.append(
                Suggestion(
                    "Modulación",
                    "bajar",
                    None,
                    "Tus notas largas oscilan (volumen o afinación) y las de la referencia no. Quita o baja el "
                    "chorus/trémolo.",
                    0,
                    "modulation",
                    "effect",
                    confidence="media",
                )
            )
    else:
        notes.append(
            "No se pudo medir modulación (chorus, trémolo): hacen falta notas o acordes "
            "sostenidos de al menos medio segundo."
        )
    return out, info, notes


# ---------------------------------------------------------------- orchestration


def recommend(diff: ToneDiff, calibration: Calibration | None = None) -> Recommendation:
    cal = calibration or Calibration()
    drive, drive_info = _drive(diff)
    comp = _compressor(diff, drive)
    effects, effects_info, notes = _effects(diff)
    time_fx = [s for s in effects if s.control_id in ("delay", "reverb", "modulation")]
    fit = fit_eq(
        diff.curve_db,
        diff.curve_sigma_db,
        diff.curve_weight,
        cal.scales,
        sigma_factor=TIME_FX_SIGMA_FACTOR if time_fx else 1.0,
    )
    warnings = list(diff.warnings)
    if time_fx:
        warnings.append(
            "La referencia tiene "
            + " y ".join(s.control.lower() for s in time_fx)
            + " distinto: el efecto cambia el balance de frecuencias medido. Ajusta primero el efecto "
            "y vuelve a comparar; la ecualización sugerida es menos fiable."
        )

    ranked: list[tuple[float, Suggestion]] = []
    if drive:
        ranked.append((float("inf"), drive))
    if comp:
        ranked.append((1e6, comp))
    ranked += _eq(
        fit,
        cal.scales,
        after_gain=drive is not None,
        significance=SIGNIFICANCE_MISMATCH if diff.register_mismatch else SIGNIFICANCE,
        low_end_masked=diff.low_end_masked,
    )
    if drive is None and not diff.register_mismatch:
        ranked += _graphic_eq(diff, fit)
    ranked.sort(key=lambda t: t[0], reverse=True)
    ordered = [s for _, s in ranked] + effects

    suggestions = [Suggestion(**{**s.to_dict(), "priority": i + 1}) for i, s in enumerate(ordered)]
    if diff.low_end_masked:
        moved = any(s.control_id == "bass" for s in suggestions)
        notes.append(_MASKED_BASS if moved else _UNKNOWN_BASS)
    character = {
        "drive": drive_info,
        "dynamics": {
            "level_range_change_db": diff.level_range_db,
            "sustain_ratio": diff.sustain_ratio,
            "attack_change_ms": diff.attack_ms,
            "verdict": comp.value if comp else "similar",
        },
    }
    return Recommendation(suggestions, fit, character, effects_info, warnings, notes)


def suggest(diff: ToneDiff, calibration: Calibration | None = None) -> list[Suggestion]:
    return recommend(diff, calibration).suggestions
