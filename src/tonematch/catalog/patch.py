"""Lectura del patch escrito como texto (F0002).

Formato, en orden de señal:

    NYC Muff: Sustain=70, Tone=58 > ZNR > FD Spring: Mix=12

Los valores son opcionales. Se aceptan los nombres del pedal (SUSTN) y los de
ToneLib (Sustain), sin distinguir mayúsculas.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from tonematch.catalog.loader import Catalog, Effect, Param, UnknownName, similar

Value = int | float | str


class PatchError(ValueError):
    """El texto del patch no se entiende o no corresponde al pedal."""


@dataclass(frozen=True)
class PatchBlock:
    effect: Effect
    values: dict[str, Value] = field(default_factory=dict)  # por id de parámetro

    def to_dict(self) -> dict:
        return {"block": self.effect.name, "params": dict(self.values)}


def _value(effect: Effect, param: Param, text: str) -> Value:
    text = text.strip()
    where = f"{effect.name} · {param.display}"
    if not text:
        raise PatchError(f"{where}: falta el valor.")
    for option in (*param.options, *param.special):
        if option.casefold() == text.casefold():
            return option
    if param.range:
        try:
            number = float(text)
        except ValueError:
            number = None
        # La comparación también descarta NaN.
        if (
            number is not None
            and param.range[0] <= number <= param.range[1]
            and number not in param.exclude
        ):
            return int(number) if number.is_integer() else number
    elif not param.options:
        return text  # rango sin confirmar o no numérico: se guarda tal cual
    hint = similar(text, list(param.options)) if param.options else ""
    raise PatchError(f"{where}: '{text}' no es válido. Admite {param.describe()}.{hint}")


def parse_patch(text: str, catalog: Catalog) -> list[PatchBlock]:
    blocks: list[PatchBlock] = []
    for chunk in text.replace("→", ">").split(">"):
        name, _, params = chunk.partition(":")
        if not name.strip():
            raise PatchError("Hay un bloque vacío en el patch. Ejemplo: NYC Muff: Sustain=70 > ZNR")
        try:
            effect = catalog.find_effect(name)
            values: dict[str, Value] = {}
            for item in filter(str.strip, params.split(",")):
                key, sep, raw = item.partition("=")
                if not sep:
                    raise PatchError(
                        f"{effect.name}: '{item.strip()}' debe escribirse como Parámetro=valor."
                    )
                param = catalog.find_param(effect, key)
                if param.id in values:
                    raise PatchError(f"{effect.name}: {param.display} está repetido.")
                values[param.id] = _value(effect, param, raw)
        except UnknownName as exc:
            raise PatchError(str(exc)) from exc
        blocks.append(PatchBlock(effect, values))
    if len(blocks) > catalog.max_effects:
        raise PatchError(
            f"El patch tiene {len(blocks)} bloques y {catalog.device} admite {catalog.max_effects}."
        )
    return blocks
