"""Informe de comparación en Markdown (para leer) y JSON (para otras herramientas o un LLM)."""

from __future__ import annotations

import json

from tonematch.analysis.compare import ToneDiff
from tonematch.analysis.features import ToneProfile
from tonematch.recommend.rules import Suggestion

REPORT_VERSION = "0.1"


def to_json(
    mine: ToneProfile,
    reference: ToneProfile,
    diff: ToneDiff,
    suggestions: list[Suggestion],
    sources: dict,
) -> str:
    return json.dumps(
        {
            "report_version": REPORT_VERSION,
            "sources": sources,
            "mine": mine.to_dict(),
            "reference": reference.to_dict(),
            "diff": diff.to_dict(),
            "suggestions": [s.to_dict() for s in suggestions],
        },
        indent=2,
        ensure_ascii=False,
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
