"""Check the LLM's plan against the catalog, the patch and the measurements (F0004).

The steps are applied in order on a copy of the patch. A step that names something that does
not exist, does not fit or goes against a measurement is discarded with its reason, never
corrected: a corrected value would no longer be the one that the explanation talks about.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from typing import Any

from tonematch.advise.request import ACTIONS, SONG_EVIDENCE, AdviceError, AdviceRequest
from tonematch.catalog.loader import Catalog, Effect, Param, UnknownName
from tonematch.catalog.patch import PatchBlock, PatchError, Value, read_value
from tonematch.songs.lint import lint_song
from tonematch.songs.model import Amp, Block, Song, SongPatch

# Catalog controls that each measured suggestion moves in the same direction.
_MOVES = {
    "gain": ("gain",),
    "bass": ("bass",),
    "middle": ("middle",),
    "treble": ("treble",),
    "presence": ("presence",),
    "compressor": ("compressor",),
    "reverb": ("reverb_decay", "reverb_mix"),
}
# Suggestions that a whole block carries out: taking it out, or adding one, goes one way.
_WHOLE_BLOCK = ("gain", "compressor", "reverb")
# Names of a tone control, and whether raising it lowers the suggestion's control. They cover
# the knobs of the real amp and the parameters that the catalog does not map to a control.
_NAMES = {
    "gain": ("gain", False),
    "gain1": ("gain", False),
    "gain2": ("gain", False),
    "input1": ("gain", False),
    "input2": ("gain", False),
    "ganancia": ("gain", False),
    "bass": ("bass", False),
    "graves": ("bass", False),
    "bajos": ("bass", False),
    "middle": ("middle", False),
    "mid": ("middle", False),
    "mids": ("middle", False),
    "medios": ("middle", False),
    "midcut": ("middle", True),
    "treble": ("treble", False),
    "agudos": ("treble", False),
    "presence": ("presence", False),
    "prsnc": ("presence", False),
    "presencia": ("presence", False),
    "reverb": ("reverb", False),
}
_GAIN_CATEGORIES = {"drive", "amp", "pedal"}
_TONE_CATEGORIES = _GAIN_CATEGORIES | {"filter"}
_OFF = "OFF"  # special value of a gain control: below its minimum


@dataclass(frozen=True)
class Setting:
    param: str  # visible name
    value: Value | None  # None: to be set by ear
    start: Value | None = None  # None: unknown
    compared: bool = True  # False: amp knob that no measurement can be matched with


@dataclass(frozen=True)
class Step:
    action: str
    block: str | None  # None for the real amplifier
    settings: tuple[Setting, ...]
    why: str
    after: str | None = None  # only for "add"; None: start of the chain


@dataclass(frozen=True)
class Discarded:
    step: str  # what the LLM proposed
    reason: str


@dataclass(frozen=True)
class Advice:
    summary: str
    steps: tuple[Step, ...]
    discarded: tuple[Discarded, ...]
    cautions: tuple[str, ...]
    chain: tuple[PatchBlock, ...]  # the patch after every step
    warnings: tuple[str, ...]  # assembly rules that the resulting patch breaks


class _Rejected(Exception):
    """The step cannot be used; the message is the reason that the player reads."""


def _clean(text: Any) -> str:
    """Return text from the LLM in one line and without terminal control characters."""
    if not isinstance(text, str):
        raise TypeError("se esperaba un texto")
    return " ".join("".join(c if c.isprintable() else " " for c in text).split())


def _against(action: str, start: Value | None, value: Value | None, invert: bool = False) -> bool:
    """Tell whether going from `start` to `value` contradicts a suggestion to raise or lower."""
    before, after = (-math.inf if v == _OFF else v for v in (start, value))
    if not isinstance(before, (int, float)) or not isinstance(after, (int, float)):
        return False
    wanted_up = (action == "subir") != invert
    return after < before if wanted_up else after > before


def _whole_block(effect: Effect) -> set[str]:
    return {c for c in _WHOLE_BLOCK if any(key in effect.controls for key in _MOVES[c])}


def _plain(param: Param, text: str) -> str:
    """Return a number the way the catalog reads it: without its unit and with a point."""
    if not param.range:
        return text
    if param.unit and text.casefold().endswith(param.unit.casefold()):
        text = text[: -len(param.unit)].strip()
    return text.replace(",", ".")


class _Plan:
    """Apply the steps of the LLM on a copy of the patch."""

    def __init__(self, request: AdviceRequest, catalog: Catalog) -> None:
        self.request, self.catalog = request, catalog
        self.chain = [PatchBlock(b.effect, dict(b.values)) for b in request.patch]
        self.removed: dict[str, dict[str, Value]] = {}
        self.amp = dict(request.section.amp.controls) if request.section else {}

    def apply(self, raw: dict) -> Step:
        evidence = {*self.request.suggestions, *([SONG_EVIDENCE] if self.request.song else [])}
        if not evidence & set(raw["based_on"]):
            raise _Rejected("no se apoya en nada de lo medido")
        action, why = raw["action"], _clean(raw["why"])
        if action not in ACTIONS:
            raise _Rejected(f"no conozco la acción '{_clean(action)}'")
        pairs = [
            (_clean(s["param"]), None if s["value"] is None else _clean(s["value"]))
            for s in raw["settings"]
        ]
        if action == "amp":
            return Step(action, None, self._amp(pairs), why)
        effect = self.catalog.find_effect(_clean(raw["block"] or ""))
        if action == "add":
            after = None if raw["after"] is None else _clean(raw["after"])
            return self._add(effect, after, pairs, why)
        at = self._find(effect)
        if action == "remove":
            self._check_whole_block(effect, "subir", "quita un bloque de lo que hay que subir")
            self.removed[effect.name] = self.chain.pop(at).values
            return Step(action, effect.name, (), why)
        values = self.chain[at].values
        settings = self._settings(effect, values, pairs)
        if not settings:
            raise _Rejected("no cambia nada")
        self._commit(effect, values, settings)
        return Step(action, effect.name, settings, why)

    def _find(self, effect: Effect) -> int:
        found = [i for i, block in enumerate(self.chain) if block.effect.name == effect.name]
        if len(found) > 1:
            raise _Rejected(f"tu patch tiene {effect.name} más de una vez y no dice cuál")
        if not found:
            raise _Rejected(f"{effect.name} no está en tu patch")
        return found[0]

    def _check_whole_block(self, effect: Effect, against: str, reason: str) -> None:
        moved = _whole_block(effect)
        if any(self.request.suggestions.get(c) == against for c in moved):
            raise _Rejected(reason)

    def _add(
        self, effect: Effect, after: str | None, pairs: list[tuple[str, str | None]], why: str
    ) -> Step:
        limit = self.catalog.max_effects
        if len(self.chain) >= limit:
            raise _Rejected(f"tu patch ya usa los {limit} bloques")
        at = 0
        if after is not None:
            previous = self.catalog.find_effect(after)
            at, after = self._find(previous) + 1, previous.name
        # Swapping a block for another is fine, and one that only moves keeps its values.
        swapped = {c for n in self.removed for c in _whole_block(self.catalog.effects[n])}
        if not _whole_block(effect) & swapped:
            self._check_whole_block(effect, "bajar", "agrega un bloque de lo que hay que bajar")
        values = dict(self.removed.get(effect.name, {}))
        settings = self._settings(effect, values, pairs)
        self._commit(effect, values, settings)
        self.removed.pop(effect.name, None)
        self.chain.insert(at, PatchBlock(effect, values))
        return Step("add", effect.name, settings, why, after)

    def _settings(
        self, effect: Effect, current: dict[str, Value], pairs: list[tuple[str, str | None]]
    ) -> tuple[Setting, ...]:
        """Read the new values. The ones that already are in place are left out."""
        found = []
        for name, text in pairs:
            param = self.catalog.find_param(effect, name)
            value = None if text is None else self._read(effect, param, text)
            start = current.get(param.id)
            if value is not None and value == start:
                continue
            for control_id, invert in self._controls(effect, param):
                self._check_direction(param.display, control_id, start, value, invert)
            found.append(Setting(param.display, value, start))
        return tuple(found)

    @staticmethod
    def _read(effect: Effect, param: Param, text: str) -> Value:
        # The catalog keeps any text for these, which is fine for a patch that already exists.
        if not param.range and not param.options and text not in param.special:
            raise _Rejected(f"no sé qué valores admite {param.display} de {effect.name}")
        return read_value(effect, param, _plain(param, text))

    @staticmethod
    def _controls(effect: Effect, param: Param) -> set[tuple[str, bool]]:
        """Return the suggestions that a parameter carries out, and whether it is inverted."""
        found = {
            (control_id, control.invert)
            for control_id, keys in _MOVES.items()
            for key in keys
            if (control := effect.controls.get(key)) and control.param == param.id
        }
        named = _NAMES.get(param.id.casefold())
        if named and not found:
            categories = _GAIN_CATEGORIES if named[0] == "gain" else _TONE_CATEGORIES
            if effect.category in categories:
                found.add(named)
        return found

    def _check_direction(
        self,
        name: str,
        control_id: str,
        start: Value | None,
        value: Value | None,
        invert: bool = False,
    ) -> None:
        action = self.request.suggestions.get(control_id)
        if action and _against(action, start, value, invert):
            raise _Rejected(f"mueve {name} al revés de lo que se midió")

    def _commit(
        self, effect: Effect, values: dict[str, Value], settings: tuple[Setting, ...]
    ) -> None:
        for s in settings:
            if s.value is not None:
                values[self.catalog.find_param(effect, s.param).id] = s.value

    def _amp(self, pairs: list[tuple[str, str | None]]) -> tuple[Setting, ...]:
        if not self.amp:
            raise _Rejected("no sé qué perillas tiene tu ampli: indícalas en una ficha")
        names = {n.casefold(): n for n in self.amp}
        # The sheet does not say the scale of the knobs, so it is taken from its own values.
        high = 10 if max(map(abs, self.amp.values())) <= 10 else 100
        low = -high if min(self.amp.values()) < 0 else 0
        found = []
        for name, text in pairs:
            knob = names.get(name.casefold())
            if knob is None:
                raise _Rejected(f"tu ampli no tiene la perilla '{name}' en la ficha")
            start = self.amp[knob]
            try:
                value = None if text is None else float(text.replace(",", "."))
            except ValueError:
                value = math.nan
            if value is not None and not math.isfinite(value):
                raise _Rejected(f"'{text}' no es un valor para {knob}")
            if value is not None and not low <= value <= high:
                raise _Rejected(f"{knob} en {text} se sale de la escala de tu ampli")
            if value == start:
                continue
            named = _NAMES.get(knob.casefold())
            if named:
                self._check_direction(knob, named[0], start, value, named[1])
            found.append(Setting(knob, value, start, compared=named is not None))
        if not found:
            raise _Rejected("no cambia nada")
        self.amp |= {s.param: s.value for s in found if s.value is not None}
        return tuple(found)

    def warnings(self) -> tuple[str, ...]:
        """Return the assembly rules of the song sheets (F0011) that the final chain breaks."""
        chain = tuple(
            Block(b.effect.name, {b.effect.param(k).display: v for k, v in b.values.items()})
            for b in self.chain
        )
        section = self.request.section or SongPatch("", "", Amp("", "", {}), ())
        song = Song("", "", (), (replace(section, chain=chain),))
        return tuple(i.message for i in lint_song(song, self.catalog) if i.level == "warning")


def _describe(raw: dict) -> str:
    """Return a step as the LLM wrote it, for the list of discarded ones."""
    verb = {"set": "Cambiar", "add": "Agregar", "remove": "Quitar", "amp": "Mover el ampli"}
    settings = ", ".join(
        _clean(s["param"]) + ("" if s["value"] is None else f" {_clean(s['value'])}")
        for s in raw["settings"]
    )
    head = " ".join(filter(None, (verb.get(raw["action"], "Paso"), _clean(raw["block"] or ""))))
    return f"{head} ({settings})" if settings else head


def check_reply(data: Any, request: AdviceRequest, catalog: Catalog) -> Advice:
    """Return the usable part of the plan. Raises `AdviceError` if it does not have its shape."""
    plan, steps, discarded = _Plan(request, catalog), [], []
    try:
        for raw in data["steps"]:
            try:
                steps.append(plan.apply(raw))
            except (_Rejected, UnknownName, PatchError) as exc:
                discarded.append(Discarded(_describe(raw), str(exc)))
        summary = _clean(data["summary"])
        cautions = tuple(_clean(c) for c in data["cautions"])
    except (KeyError, TypeError, AttributeError) as exc:
        raise AdviceError("La respuesta no tiene la forma esperada. Vuelve a intentarlo.") from exc
    return Advice(
        summary, tuple(steps), tuple(discarded), cautions, tuple(plan.chain), plan.warnings()
    )
