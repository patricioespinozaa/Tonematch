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
from tonematch.catalog.loader import Catalog, Effect, UnknownName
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
_AMP_KNOBS = {"mid": "middle", "mids": "middle"}  # other names of the same knob


@dataclass(frozen=True)
class Setting:
    param: str  # visible name
    value: Value | None  # None: to be set by ear
    start: Value | None = None  # None: unknown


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
    if isinstance(start, str) or isinstance(value, str) or start is None or value is None:
        return False
    change = (value - start) * (-1 if invert else 1)
    return change < 0 if action == "subir" else change > 0


class _Plan:
    """Apply the steps of the LLM on a copy of the patch."""

    def __init__(self, request: AdviceRequest, catalog: Catalog) -> None:
        self.request, self.catalog = request, catalog
        self.chain = [PatchBlock(b.effect, dict(b.values)) for b in request.patch]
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
            del self.chain[at]
            return Step(action, effect.name, (), why)
        values = self.chain[at].values
        settings = self._settings(effect, values, pairs)
        if not settings:
            raise _Rejected("no cambia nada")
        self._commit(effect, values, settings)
        return Step(action, effect.name, settings, why)

    def _find(self, effect: Effect) -> int:
        for i, block in enumerate(self.chain):
            if block.effect.name == effect.name:
                return i
        raise _Rejected(f"{effect.name} no está en tu patch")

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
        values: dict[str, Value] = {}
        settings = self._settings(effect, values, pairs)
        self._commit(effect, values, settings)
        self.chain.insert(at, PatchBlock(effect, values))
        return Step("add", effect.name, settings, why, after)

    def _settings(
        self, effect: Effect, current: dict[str, Value], pairs: list[tuple[str, str | None]]
    ) -> tuple[Setting, ...]:
        """Read the new values. The ones that already are in place are left out."""
        found = []
        for name, text in pairs:
            param = self.catalog.find_param(effect, name)
            value = None if text is None else read_value(effect, param, text)
            start = current.get(param.id)
            if value is not None and value == start:
                continue
            for control_id, action in self.request.suggestions.items():
                for key in _MOVES.get(control_id, ()):
                    control = effect.controls.get(key)
                    if control and control.param == param.id:
                        self._check_direction(param.display, action, start, value, control.invert)
            found.append(Setting(param.display, value, start))
        return tuple(found)

    @staticmethod
    def _check_direction(
        name: str, action: str, start: Value | None, value: Value | None, invert: bool = False
    ) -> None:
        if _against(action, start, value, invert):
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
            if value == start:
                continue
            key = _AMP_KNOBS.get(knob.casefold(), knob.casefold())
            if key in self.request.suggestions:
                self._check_direction(knob, self.request.suggestions[key], start, value)
            found.append(Setting(knob, value, start))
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
