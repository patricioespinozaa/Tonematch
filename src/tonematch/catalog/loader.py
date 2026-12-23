"""Reading and validation of a pedal's catalog (F0002). It does not decide what to suggest."""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from functools import cache
from importlib import resources

DEFAULT_CATALOG = "g1x_four.json"
CONTROL_IDS = {
    "gain",
    "bass",
    "middle",
    "treble",
    "presence",
    "compressor",
    "delay_time",
    "reverb_decay",
    "reverb_mix",
    "tremolo_rate",
    "tremolo_depth",
    "chorus_rate",
    "chorus_depth",
}


class CatalogError(ValueError):
    """The catalog JSON does not have the expected shape."""


class UnknownName(ValueError):
    """Block, category or parameter that is not in the catalog."""


def similar(name: str, options: list[str]) -> str:
    """Text "¿Quisiste decir X?" (did you mean X?) if there is a similar name; otherwise empty."""
    by_key = {o.casefold(): o for o in options}
    close = difflib.get_close_matches(name.casefold(), list(by_key), n=1, cutoff=0.6)
    return f" ¿Quisiste decir {by_key[close[0]]}?" if close else ""


@dataclass(frozen=True)
class Param:
    id: str  # name on the pedal
    label: str | None = None  # name seen in ToneLib Zoom
    range: tuple[float, float] | None = None
    options: tuple[str, ...] = ()
    special: tuple[str, ...] = ()  # values outside the numeric range, e.g. OFF
    exclude: tuple[float, ...] = ()
    unit: str | None = None
    raw: str | None = None  # range that is not a simple number, as Zoom publishes it
    unconfirmed: str | None = None

    @property
    def display(self) -> str:
        return self.label or self.id

    @property
    def span(self) -> float:
        if self.range is None:
            raise ValueError(f"{self.id} no tiene un rango numérico.")
        return self.range[1] - self.range[0]

    def describe(self) -> str:
        if self.range:
            text = f"{self.range[0]:g} a {self.range[1]:g}" + (f" {self.unit}" if self.unit else "")
        else:
            text = " / ".join(self.options) or self.raw or "sin datos"
        if self.special:
            text += " o " + " / ".join(self.special)
        return text


@dataclass(frozen=True)
class Control:
    """Parameter that plays the role of a generic control (Gain, Bass, delay_time…)."""

    param: str
    invert: bool = False  # raising the parameter lowers the control (e.g. MdCut)


@dataclass(frozen=True)
class Effect:
    name: str
    category: str
    params: tuple[Param, ...]
    controls: dict[str, Control] = field(default_factory=dict)
    eq_bands_hz: dict[str, float] = field(default_factory=dict)
    guitar_lab: bool | None = None  # True: it must be installed; None: unconfirmed
    unconfirmed: str | None = None

    def param(self, param_id: str) -> Param:
        return next(p for p in self.params if p.id == param_id)


@dataclass(frozen=True)
class Catalog:
    device: str
    firmware: str
    version: str
    max_effects: int
    effects: dict[str, Effect]
    aliases: dict[str, str]
    suggested: dict[str, str]
    newer_effects: tuple[str, ...] = ()

    @property
    def categories(self) -> list[str]:
        return list(dict.fromkeys(e.category for e in self.effects.values()))

    def find_effect(self, name: str) -> Effect:
        key = name.strip().casefold()
        for effect in self.effects.values():
            if effect.name.casefold() == key:
                return effect
        for newer in self.newer_effects:
            if newer.casefold() == key:
                raise UnknownName(
                    f"{newer} es posterior a la lista oficial y el catálogo no tiene sus parámetros."
                )
        hint = similar(name, list(self.effects))
        raise UnknownName(f"'{name.strip()}' no está en el catálogo de {self.device}.{hint}")

    def find_param(self, effect: Effect, name: str) -> Param:
        key = name.strip().casefold()
        for p in effect.params:
            if key in {n.casefold() for n in (p.id, p.label, self.aliases.get(p.id)) if n}:
                return p
        names = [p.display for p in effect.params]
        raise UnknownName(
            f"{effect.name} no tiene el parámetro '{name.strip()}'."
            f"{similar(name, names)} Tiene: {', '.join(names)}."
        )


def _param(raw: dict, where: str) -> Param:
    kinds = [k for k in ("range", "options", "raw") if k in raw]
    if "id" not in raw or len(kinds) != 1:
        raise CatalogError(f"{where}: se espera 'id' y uno de 'range', 'options' o 'raw'.")
    where = f"{where} ({raw['id']})"
    if "range" in raw:
        r = raw["range"]
        numeric = all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in r)
        if len(r) != 2 or not numeric or r[0] >= r[1]:
            raise CatalogError(f"{where}: 'range' debe ser [mínimo, máximo].")
    if "options" in raw and len(raw["options"]) < 2:
        raise CatalogError(f"{where}: 'options' necesita al menos dos valores.")
    if raw.get("raw", "") is None and not raw.get("unconfirmed"):
        raise CatalogError(f"{where}: un rango desconocido debe llevar 'unconfirmed'.")
    return Param(
        id=raw["id"],
        label=raw.get("label"),
        range=tuple(raw["range"]) if "range" in raw else None,
        options=tuple(raw.get("options", ())),
        special=tuple(raw.get("special", ())),
        exclude=tuple(raw.get("exclude", ())),
        unit=raw.get("unit"),
        raw=raw.get("raw"),
        unconfirmed=raw.get("unconfirmed"),
    )


def _effect(raw: dict, category: str, where: str) -> Effect:
    if not raw.get("name") or not raw.get("params"):
        raise CatalogError(f"{where}: faltan 'name' o 'params'.")
    where = f"{where} ({raw['name']})"
    params = tuple(_param(p, f"{where}.params[{i}]") for i, p in enumerate(raw["params"]))
    numeric = {p.id for p in params if p.range}
    if len({p.id for p in params}) != len(params):
        raise CatalogError(f"{where}: hay parámetros repetidos.")
    controls = {k: Control(**v) for k, v in raw.get("controls", {}).items()}
    for key, control in controls.items():
        # The depth of a chorus can be a selector (CloneCho); the rest move in points.
        valid = {p.id for p in params} if key == "chorus_depth" else numeric
        if key not in CONTROL_IDS or control.param not in valid:
            raise CatalogError(f"{where}.controls.{key}: control o parámetro inválido.")
    bands = raw.get("eq_bands_hz", {})
    if not set(bands) <= numeric:
        raise CatalogError(f"{where}.eq_bands_hz: parámetro inexistente.")
    return Effect(
        raw["name"],
        category,
        params,
        controls,
        bands,
        raw.get("guitar_lab"),
        raw.get("unconfirmed"),
    )


def parse_catalog(data: dict) -> Catalog:
    effects: dict[str, Effect] = {}
    try:
        for category, items in data["categories"].items():
            for i, raw in enumerate(items):
                effect = _effect(raw, category, f"categories.{category}[{i}]")
                if effect.name in effects:
                    raise CatalogError(f"categories.{category}[{i}]: {effect.name} está repetido.")
                effects[effect.name] = effect
        catalog = Catalog(
            data["device"],
            data["firmware"],
            data["catalog_version"],
            data["max_effects_per_patch"],
            effects,
            data.get("aliases", {}),
            data["suggested_blocks"],
            tuple(e["name"] for e in data.get("newer_effects", [])),
        )
    except KeyError as exc:
        raise CatalogError(f"Falta {exc} en el catálogo.") from exc
    for need, name in catalog.suggested.items():
        if name not in effects:
            raise CatalogError(f"suggested_blocks.{need}: {name} no existe.")
    return catalog


@cache
def load_catalog(name: str = DEFAULT_CATALOG) -> Catalog:
    text = resources.files("tonematch.catalog").joinpath(name).read_text(encoding="utf-8")
    return parse_catalog(json.loads(text))
