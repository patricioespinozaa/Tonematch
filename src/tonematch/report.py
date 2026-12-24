"""Comparison report in Markdown (to read) and JSON (for the web, other tools or an LLM)."""

from __future__ import annotations

import json

import numpy as np

from tonematch.analysis.spectrum import CENTERS_HZ
from tonematch.service import ComparisonResult

# 0.2: `summary`. 0.3 (F0009): `curve`, `eq_fit`, `character`, `effects`, `calibration`,
# `warnings`, `notes`; suggestions with `control_id`, `category`, `value`, `confidence`.
# 0.4 (F0002): `device` at the root and in each suggestion; `value_db`.
# 0.5 (F0013): `song`, the sheet and patch used as the starting point, or null.
REPORT_VERSION = "0.5"
BAND_THRESHOLD_DB = 2.0


def _band_thresholds(result: ComparisonResult) -> dict[str, float]:
    return {
        b: round(max(BAND_THRESHOLD_DB, 2 * s), 1) for b, s in result.diff.band_sigma_db.items()
    }


def _reference_summary(result: ComparisonResult) -> dict:
    """Combined reference profile (median of the references) for the interface."""
    refs = [r.to_dict() for r in result.references]
    if len(refs) == 1:
        return refs[0]

    def med(values):
        v = [x for x in values if x is not None]
        return float(np.median(v)) if v else None

    out = dict(refs[0])
    out["band_levels_db"] = {
        b: med([r["band_levels_db"][b] for r in refs]) for b in refs[0]["band_levels_db"]
    }
    for key in (
        "spectral_centroid_hz",
        "spectral_flatness",
        "crest_factor_db",
        "f0_median_hz",
        "harmonic_richness_db",
        "inharmonic_db",
    ):
        out[key] = med([r[key] for r in refs])
    out["curve_db"] = result.diff.reference_curve_db
    dyn = [r["dynamics"] for r in refs if r["dynamics"]]
    if dyn:
        out["dynamics"] = {
            k: (med([d[k] for d in dyn]) if not isinstance(dyn[0][k], int) else dyn[0][k])
            for k in dyn[0]
        }
    return out


def summarize(result: ComparisonResult) -> dict:
    diff, sugg = result.diff, result.suggestions
    values = list(diff.band_db.values())
    return {
        "mean_abs_db": round(sum(abs(v) for v in values) / len(values), 2),
        "distance_db": round(diff.distance_db(), 2),
        "band_threshold_db": BAND_THRESHOLD_DB,
        "band_thresholds_db": _band_thresholds(result),
        "suggestion_count": len(sugg),
        "first_control": sugg[0].control if sugg else None,
        "explained_pct": round(result.recommendation.fit.explained_pct, 1),
    }


def _finite(obj):
    """Strict JSON: NaN/±inf (e.g. the standard error of an unselected knob) become null."""
    if isinstance(obj, float):
        return obj if np.isfinite(obj) else None
    if isinstance(obj, dict):
        return {k: _finite(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_finite(v) for v in obj]
    if isinstance(obj, np.generic):
        return _finite(obj.item())
    return obj


def to_dict(result: ComparisonResult, sources: dict) -> dict:
    return _finite(_to_dict(result, sources))


def _to_dict(result: ComparisonResult, sources: dict) -> dict:
    diff, rec = result.diff, result.recommendation
    return {
        "report_version": REPORT_VERSION,
        "sources": sources,
        "song": None
        if result.song is None
        else {
            "file": result.song.file,
            "title": result.song.title,
            "artist": result.song.artist,
            "patch": result.song.patch,
        },
        "summary": summarize(result),
        "warnings": rec.warnings,
        "notes": rec.notes,
        "mine": result.mine.to_dict(),
        "reference": _reference_summary(result),
        "references": [r.to_dict() for r in result.references],
        "diff": {
            k: v
            for k, v in diff.to_dict().items()
            if k in ("band_db", "band_sigma_db", "centroid_ratio", "flatness_ratio", "crest_db")
        },
        "curve": {
            "centers_hz": [float(c) for c in CENTERS_HZ],
            "diff_db": diff.curve_db,
            "sigma_db": diff.curve_sigma_db,
            "weight": diff.curve_weight,
            "mine_db": diff.mine_curve_db,
            "reference_db": diff.reference_curve_db,
            "reference_spread_db": diff.reference_spread_db,
            "fit_db": rec.fit.fit_db,
            "residual_db": rec.fit.residual_db,
        },
        "eq_fit": {
            "points": {c: round(v, 1) for c, v in rec.fit.points.items()},
            "stderr_points": {c: round(v, 1) for c, v in rec.fit.stderr.items()},
            "distance_before_db": round(rec.fit.distance_before_db, 2),
            "distance_after_db": round(rec.fit.distance_after_db, 2),
            "explained_pct": round(rec.fit.explained_pct, 1),
        },
        "character": rec.character,
        "effects": rec.effects,
        "calibration": {
            **result.calibration.summary(),
            "learned_now": {c: round(v, 2) for c, v in result.learned.items()},
        },
        "device": {
            "name": result.catalog.device,
            "firmware": result.catalog.firmware,
            "catalog_version": result.catalog.version,
            "patch": None if result.patch is None else [b.to_dict() for b in result.patch],
        },
        "suggestions": [
            {**s.to_dict(), "device": t.to_dict()}
            for s, t in zip(result.suggestions, result.targets, strict=True)
        ],
    }


def to_json(result: ComparisonResult, sources: dict) -> str:
    return json.dumps(to_dict(result, sources), indent=2, ensure_ascii=False, allow_nan=False)


def to_markdown(result: ComparisonResult, sources: dict) -> str:
    diff, rec = result.diff, result.recommendation
    s = summarize(result)
    lines = [
        "# Comparación de tono",
        "",
        f"- **Mi grabación:** `{sources['mine']}`",
        "- **Referencia(s):** " + ", ".join(f"`{r}`" for r in sources["reference"]),
        f"- **Distancia de tono:** {s['distance_db']:.1f} dB · las perillas explican el "
        f"{s['explained_pct']:.0f} % de la diferencia".replace(".", ","),
    ]
    if result.song:
        # A line break in a title could pass for a line of the report.
        sheet = f"{result.song.title} · patch `{result.song.patch}`".replace("\n", "\\n")
        lines.append(f"- **Ficha:** {sheet}")
    lines.append("")
    for w in rec.warnings:
        lines += [f"> ⚠ {w}", ""]
    lines += [
        "## Diferencias por banda (referencia − mía)",
        "",
        "| banda | dB | umbral |",
        "|---|---|---|",
    ]
    th = s["band_thresholds_db"]
    lines += [f"| {b} | {v:+.1f} | ±{th.get(b, 2):.1f} |" for b, v in diff.band_db.items()]
    eff = rec.effects
    lines += [
        "",
        f"- Saturación: {rec.character['drive']['verdict']} (cresta {diff.crest_db:+.1f} dB)",
        f"- Dinámica: {rec.character['dynamics']['verdict']}",
        (
            f"- Reverb: {eff['reverb']['verdict']} · Delay: {eff['delay']['verdict']} · "
            f"Modulación: {eff['modulation']['verdict']}"
        ),
        "",
        "## Cambios sugeridos",
        "",
    ]
    if not result.suggestions:
        lines.append(
            "Las diferencias están dentro de la incertidumbre: no hay cambios claros que sugerir."
        )
    for sg, target in zip(result.suggestions, result.targets, strict=True):
        amount = (
            f" ~{sg.knob_delta} puntos" if sg.knob_delta else (f" ({sg.value})" if sg.value else "")
        )
        lines.append(
            f"{sg.priority}. **{sg.action.capitalize()} {sg.control}**{amount} "
            f"[confianza {sg.confidence}]. {sg.reason}"
        )
        lines.append(f"   - En el pedal: {target.text}")
    if result.suggestions and result.patch is None:
        lines += ["", "_Indica tu patch con `--patch` para ver el bloque y el valor exactos._"]
    if rec.notes:
        lines += ["", *[f"- _{n}_" for n in rec.notes]]
    lines += [
        "",
        "> Aplica uno o dos cambios, vuelve a grabar el mismo fragmento y compara otra vez.",
    ]
    return "\n".join(lines)
