"""Text of the advice for the terminal, in Spanish (F0004)."""

from __future__ import annotations

from collections.abc import Iterable

from tonematch.advise.check import Advice, Setting, Step
from tonematch.advise.client import Reply
from tonematch.advise.request import AdviceRequest, printable, value_text
from tonematch.catalog.patch import PatchBlock


def patch_text(chain: Iterable[PatchBlock]) -> str:
    """Return a patch the way `--patch` reads it."""
    blocks = []
    for block in chain:
        params = ", ".join(
            f"{block.effect.param(k).display}={value_text(v)}" for k, v in block.values.items()
        )
        blocks.append(block.effect.name + (f": {params}" if params else ""))
    return " > ".join(blocks)


def _setting(setting: Setting, new: bool) -> str:
    text = _change(setting, new)
    return text if setting.compared else f"{text} (sin comparar con lo medido)"


def _change(setting: Setting, new: bool) -> str:
    if setting.value is None:
        start = "" if setting.start is None else f" (está en {value_text(setting.start)})"
        return f"{setting.param}: de oído{start}"
    value = value_text(setting.value)
    if setting.start is not None:
        return f"{setting.param}: {value_text(setting.start)} → {value}"
    return f"{setting.param}: {value}" + ("" if new else " (no sé en cuánto está ahora)")


def _step(step: Step) -> str:
    new = step.action in ("add", "replace")
    settings = ", ".join(_setting(s, new) for s in step.settings)
    if step.action in ("add", "move"):
        place = f"después de {step.after}" if step.after else "al inicio de la cadena"
        head = f"{'Agrega' if new else 'Mueve'} {step.block} {place}"
    elif step.action == "replace":
        head = f"Cambia {step.block} por {step.new_block}"
    elif step.action == "remove":
        head = f"Quita {step.block}"
    else:
        head = step.block or "Tu ampli"
    return f"**{head}**" + (f" · {settings}" if settings else "")


def render_advice(advice: Advice, request: AdviceRequest, reply: Reply) -> str:
    """Return the plan in Markdown: steps, resulting patch, warnings and what was discarded."""
    lines = ["# Plan sugerido por un LLM", "", advice.summary, ""]
    if request.patch_from_sheet:
        lines += [
            "> El informe no incluye tu patch: supuse que grabaste con el de la ficha.",
            "",
        ]
    if not advice.steps:
        lines += ["Ningún paso pasó la revisión. Usa las sugerencias del informe.", ""]
    for i, step in enumerate(advice.steps, 1):
        lines += [f"{i}. {_step(step)}", f"   {step.why}"]
    if any(s.action != "amp" for s in advice.steps):
        final = patch_text(advice.chain) or "sin efectos"
        lines += ["", "Tu patch quedaría así:", "", f"    {final}"]
    notes = [*advice.warnings, *advice.cautions]
    if notes:
        lines += ["", "## Ten en cuenta", "", *(f"- {n}" for n in notes)]
    if advice.discarded:
        lines += ["", "## Descartado al revisarlo", ""]
        lines += [f"- {d.step}: {d.reason}" for d in advice.discarded]
    lines += [
        "",
        (
            "> Lo escribió un modelo a partir de las mediciones. Los bloques y valores existen en tu "
            "pedal, pero el resultado se juzga de oído: aplica uno o dos cambios y compara otra vez."
        ),
        "",
        (
            f"_{reply.model} · {reply.input_tokens} tokens de entrada y {reply.output_tokens} de "
            "salida._"
        ),
    ]
    return printable("\n".join(lines))  # the sheet can come from someone else


def render_preview(request: AdviceRequest) -> str:
    """Return what would be sent: the player's data in full, and the size of the fixed part."""
    return "\n".join(
        [
            "Esto es todo lo tuyo que se enviaría a la API de Claude (Anthropic):",
            "",
            request.data,
            "",
            (
                f"Además van las instrucciones y el catálogo del pedal ({len(request.system)} "
                "caracteres, iguales para todos). No se envió nada."
            ),
        ]
    )
