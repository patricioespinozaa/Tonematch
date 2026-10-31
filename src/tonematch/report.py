"""Informe de comparación en Markdown (para leer) y JSON (para la web, otras herramientas o un LLM)."""

from __future__ import annotations

import json

from tonematch.analysis.compare import ToneDiff
from tonematch.analysis.features import ToneProfile
from tonematch.recommend.rules import BAND_THRESHOLD_DB, Suggestion

# 0.2: se agrega `summary` (diferencia media, umbral, cantidad de sugerencias).
REPORT_VERSION = "0.2"


def summarize(diff: ToneDiff, suggestions: list[Suggestion]) -> dict:
    values = list(diff.band_db.values())
    return {
        "mean_abs_db": round(sum(abs(v) for v in values) / len(values), 2),
        "band_threshold_db": BAND_THRESHOLD_DB,
        "suggestion_count": len(suggestions),
        "first_control": suggestions[0].control if suggestions else None,
    }


def to_dict(
    mine: ToneProfile,
    reference: ToneProfile,
    diff: ToneDiff,
    suggestions: list[Suggestion],
    sources: dict,
) -> dict:
    return {
        "report_version": REPORT_VERSION,
        "sources": sources,
        "summary": summarize(diff, suggestions),
        "mine": mine.to_dict(),
        "reference": reference.to_dict(),
        "diff": diff.to_dict(),
        "suggestions": [s.to_dict() for s in suggestions],
    }


def to_json(
    mine: ToneProfile,
    reference: ToneProfile,
    diff: ToneDiff,
    suggestions: list[Suggestion],
    sources: dict,
) -> str:
    return json.dumps(
        to_dict(mine, reference, diff, suggestions, sources), indent=2, ensure_ascii=False
    )


def to_markdown(diff: ToneDiff, suggestions: list[Suggestion], sources: dict) -> str:
    lines = [
        "# Comparación de tono",
        "",
        f"- **Mi grabación:** `{sources['mine']}`",
        "- **Referencia(s):** " + ", ".join(f"`{r}`" for r in sources["reference"]),
        "",
        "## Diferencias por banda (referencia − mía)",
        "",
        "| banda | dB |",
        "|---|---|",
        *[f"| {b} | {v:+.1f} |" for b, v in diff.band_db.items()],
        "",
        f"- Diferencia media: {summarize(diff, suggestions)['mean_abs_db']:.1f} dB",
        f"- Brillo (centroide): referencia x{diff.centroid_ratio:.2f}",
        f"- Saturación (planitud): referencia x{diff.flatness_ratio:.2f}",
        f"- Dinámica (cresta): {diff.crest_db:+.1f} dB",
        "",
        "## Cambios sugeridos",
        "",
    ]
    if not suggestions:
        lines.append("Las diferencias están dentro del umbral: no hay cambios claros que sugerir.")
    for s in suggestions:
        amount = f" ~{s.knob_delta} puntos" if s.knob_delta else ""
        lines.append(f"{s.priority}. **{s.action.capitalize()} {s.control}**{amount}. {s.reason}")
    lines += [
        "",
        "> Aplica uno o dos cambios, vuelve a grabar el mismo fragmento y compara otra vez.",
    ]
    return "\n".join(lines)
