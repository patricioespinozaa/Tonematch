"""Check the LLM's plan against the catalog, the patch and the measurements (F0004).

The steps are applied in order on a copy of the patch. A step that names something that does
not exist, does not fit or goes against a measurement is discarded with its reason, never
corrected: a corrected value would no longer be the one that the explanation talks about.
"""

from __future__ import annotations

import math
import re
from collections.abc import Collection
from dataclasses import dataclass, replace
from typing import Any, NamedTuple

from tonematch.advise.request import (
    ACTIONS,
    SONG_EVIDENCE,
    AdviceError,
    AdviceRequest,
    value_text,
)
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
_NO_GAIN = {"Aco.Sim"}  # in the drive category, but it does not distort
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
    compared: bool = True  # False: it could not be compared with the measurements


@dataclass(frozen=True)
class Step:
    action: str
    block: str | None  # None for the real amplifier
    settings: tuple[Setting, ...]
    why: str
    after: str | None = None  # for "add" and "move"; None: start of the chain
    new_block: str | None = None  # only for "replace"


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


class _Role(NamedTuple):
    """What a parameter does in terms of the suggestions."""

    control_id: str
    key: str  # same key: comparable between blocks. Decay and Mix both raise the reverb
    invert: bool


def _roles(effect: Effect, param: Param) -> list[_Role]:
    found = [
        _Role(control_id, f"{key}_cut" if control.invert else key, control.invert)
        for control_id, keys in _MOVES.items()
        for key in keys
        if (control := effect.controls.get(key)) and control.param == param.id
    ]
    named = _NAMES.get(param.id.casefold())
    if named and not found:
        control_id, invert = named
        categories = _GAIN_CATEGORIES if control_id == "gain" else _TONE_CATEGORIES
        if effect.category in categories:
            found.append(_Role(control_id, f"{control_id}_cut" if invert else control_id, invert))
    return found


def _kinds(effect: Effect) -> set[str]:
    """Return the suggestions that having this block at all carries out."""
    moved = {role.control_id for p in effect.params for role in _roles(effect, p)}
    # Some drives have no parameter called Gain.
    if effect.category == "drive" and effect.name not in _NO_GAIN:
        moved.add("gain")
    return moved & set(_WHOLE_BLOCK)


def _positions(block: PatchBlock) -> dict[tuple[str, str], float]:
    """Return how far up each control is, from 0 to 1, to compare two different blocks.

    The key is `(control_id, key)` of its role. With two gain inputs, the highest one counts.
    """
    found: dict[tuple[str, str], float] = {}
    for param_id, value in block.values.items():
        param = block.effect.param(param_id)
        if not param.range or (isinstance(value, str) and value != _OFF):
            continue
        up = 0.0 if value == _OFF else (value - param.range[0]) / param.span
        for role in _roles(block.effect, param):
            place = round(1 - up if role.invert else up, 3)
            key = (role.control_id, role.key)
            found[key] = max(place, found.get(key, 0.0))
    return found


def _all_keys(effect: Effect) -> set[tuple[str, str]]:
    return {(role.control_id, role.key) for p in effect.params for role in _roles(effect, p)}


def _pairs(
    before: Collection[tuple[str, str]], after: Collection[tuple[str, str]]
) -> list[tuple[tuple[str, str], tuple[str, str]]]:
    """Match the controls of two blocks: each with itself, or else a knob with its cut.

    A cut is matched with a knob only if the blocks have no other control of that kind in common.
    """
    same = [(key, key) for key in before if key in after]
    shared = {control_id for (control_id, _), _ in same}
    return same + [
        (was, now)
        for was in before
        for now in after
        if was[0] == now[0]
        and was[0] not in shared
        and was[1].removesuffix("_cut") == now[1].removesuffix("_cut")
    ]


def _point(text: str) -> str:
    """Turn a decimal comma into a point. `1,500` stays: it can be a thousands separator."""
    return text if re.search(r",\d{3}\b", text) else text.replace(",", ".")


def _plain(param: Param, text: str) -> str:
    """Return a number the way the catalog reads it: without its unit and with a point."""
    if not param.range:
        return text
    if param.unit and text.casefold().endswith(param.unit.casefold()):
        text = text[: -len(param.unit)].strip()
    return _point(text)


class _Plan:
    """Apply the steps of the LLM on a copy of the patch.

    Each step is judged by itself, so swapping and moving a block are one action each. If the LLM
    still writes a swap as a removal and an addition, `check_reply` keeps both or neither: with
    `separate` False, those two actions are rejected.
    """

    def __init__(self, request: AdviceRequest, catalog: Catalog, separate: bool = True) -> None:
        self.separate = separate
        self.settled: set[str] = set()  # blocks that a step brought or took out
        self.request, self.catalog = request, catalog
        self.chain = [PatchBlock(b.effect, dict(b.values)) for b in request.patch]
        self.amp = dict(request.section.amp.controls) if request.section else {}
        # The sheet does not say the scale of the knobs, so it is taken from its own values.
        self.amp_high = 10 if max(map(abs, self.amp.values()), default=0) <= 10 else 100
        self.amp_low = -self.amp_high if min(self.amp.values(), default=0) < 0 else 0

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
        after = None if raw["after"] is None else _clean(raw["after"])
        if action in ("add", "remove") and not self.separate:
            raise _Rejected("otro bloque que se quitaba o agregaba no sirve, y pueden ir juntos")
        if effect.name in self.settled:
            raise _Rejected(f"otro paso ya agregó o quitó {effect.name}")
        if action == "add":
            return self._add(effect, after, pairs, why)
        at = self._find(effect)
        if action == "remove":
            self._check_kinds(_kinds(effect), set())
            del self.chain[at]
            self.settled.add(effect.name)
            return Step(action, effect.name, (), why)
        if action == "move":
            return self._move(at, after, pairs, why)
        if action == "replace":
            new = self.catalog.find_effect(_clean(raw["new_block"] or ""))
            return self._replace(at, new, pairs, why)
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

    def _check_kinds(self, before: set[str], after: set[str]) -> None:
        """Reject losing a kind of block that should go up, or gaining one that should go down."""
        wrong = {c: "subir" for c in before - after} | {c: "bajar" for c in after - before}
        if any(self.request.suggestions.get(c) == action for c, action in wrong.items()):
            raise _Rejected("quita o agrega un bloque al revés de lo que se midió")

    def _bring(
        self, effect: Effect, pairs: list[tuple[str, str | None]]
    ) -> tuple[PatchBlock, tuple[Setting, ...]]:
        """Return a new block with its values. No other step can touch it afterwards."""
        if any(b.effect.name == effect.name for b in self.chain):
            raise _Rejected(f"{effect.name} ya está en tu patch")
        if effect.name in self.settled:
            raise _Rejected(f"otro paso ya agregó o quitó {effect.name}")
        block = PatchBlock(effect, {})
        settings = self._settings(effect, block.values, pairs)
        self._commit(effect, block.values, settings)
        gains = [
            block.values.get(p.id)
            for p in effect.params
            if any(role.control_id == "gain" for role in _roles(effect, p))
        ]
        if gains and all(v == _OFF for v in gains):
            raise _Rejected(f"deja {effect.name} sin ninguna entrada encendida")
        return block, settings

    def _place(self, after: str | None) -> tuple[int, str | None]:
        """Return the position after a block, and its name. None: the start of the chain."""
        if after is None:
            return 0, None
        previous = self.catalog.find_effect(after)
        return self._find(previous) + 1, previous.name

    def _add(
        self, effect: Effect, after: str | None, pairs: list[tuple[str, str | None]], why: str
    ) -> Step:
        limit = self.catalog.max_effects
        if len(self.chain) >= limit:
            raise _Rejected(f"tu patch ya usa los {limit} bloques")
        self._check_kinds(set(), _kinds(effect))
        at, after = self._place(after)
        block, settings = self._bring(effect, pairs)
        self.chain.insert(at, block)
        self.settled.add(effect.name)
        return Step("add", effect.name, settings, why, after)

    def _move(
        self, at: int, after: str | None, pairs: list[tuple[str, str | None]], why: str
    ) -> Step:
        block = self.chain[at]
        to, after = self._place(after)
        settings = self._settings(block.effect, block.values, pairs)
        stays = to in (at, at + 1)
        if stays and not settings:
            raise _Rejected("no cambia nada")
        self._commit(block.effect, block.values, settings)
        if stays:
            return Step("set", block.effect.name, settings, why)
        del self.chain[at]
        self.chain.insert(to - (to > at), block)
        return Step("move", block.effect.name, settings, why, after)

    def _replace(self, at: int, new: Effect, pairs: list[tuple[str, str | None]], why: str) -> Step:
        old = self.chain[at]
        self._check_kinds(_kinds(old.effect), _kinds(new))
        block, settings = self._bring(new, pairs)
        before, after = _positions(old), _positions(block)
        for was, now in _pairs(before, after):
            name = f"{old.effect.name} a {new.name}"
            self._check_direction(name, was[0], before[was], after[now])
        comparable = {now for _, now in _pairs(before, _all_keys(new))}
        self.chain[at] = block
        self.settled |= {old.effect.name, new.name}
        measured = {
            s.param
            for s in settings
            for role in _roles(new, self.catalog.find_param(new, s.param))
            if role.control_id in self.request.suggestions
            and (role.control_id, role.key) not in comparable
        }
        settings = tuple(replace(s, compared=s.param not in measured) for s in settings)
        return Step("replace", old.effect.name, settings, why, new_block=new.name)

    def _settings(
        self, effect: Effect, current: dict[str, Value], pairs: list[tuple[str, str | None]]
    ) -> tuple[Setting, ...]:
        """Read the new values. The ones that already are in place are left out."""
        in_patch = any(b.values is current for b in self.chain)
        found = []
        for name, text in pairs:
            param = self.catalog.find_param(effect, name)
            start = current.get(param.id)
            if text is not None and start is not None and text == value_text(start):
                continue
            value = None if text is None else self._read(effect, param, text)
            if value is not None and value == start:
                continue
            # In the patch, OFF is never an increase, even if the current value is unknown.
            known = start
            if start is None and in_patch and param.range and value == _OFF:
                known = param.range[1]
            for role in _roles(effect, param):
                self._check_direction(param.display, role.control_id, known, value, role.invert)
            found.append(Setting(param.display, value, start))
        return tuple(found)

    @staticmethod
    def _read(effect: Effect, param: Param, text: str) -> Value:
        # The catalog keeps any text for these, which is fine for a patch that already exists.
        if not param.range and not param.options and text not in param.special:
            raise _Rejected(f"no sé qué valores admite {param.display} de {effect.name}")
        return read_value(effect, param, _plain(param, text))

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
        found = []
        for name, text in pairs:
            knob = names.get(name.casefold())
            if knob is None:
                raise _Rejected(f"tu ampli no tiene la perilla '{name}' en la ficha")
            start = self.amp[knob]
            try:
                value = None if text is None else float(_point(text))
            except ValueError:
                value = math.nan
            if value is not None and not math.isfinite(value):
                raise _Rejected(f"'{text}' no es un valor para {knob}")
            if value is not None and not self.amp_low <= value <= self.amp_high:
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
    verb = {
        "set": "Cambiar",
        "add": "Agregar",
        "remove": "Quitar",
        "move": "Mover",
        "replace": "Reemplazar",
        "amp": "Mover el ampli",
    }
    settings = ", ".join(
        _clean(s["param"]) + ("" if s["value"] is None else f" {_clean(s['value'])}")
        for s in raw["settings"]
    )
    head = " ".join(filter(None, (verb.get(raw["action"], "Paso"), _clean(raw["block"] or ""))))
    if raw["action"] == "replace":
        head += f" por {_clean(raw['new_block'] or '')}"
    return f"{head} ({settings})" if settings else head


def _apply_all(plan: _Plan, raw_steps: list) -> tuple[list[Step], list[tuple[dict, Discarded]]]:
    """Apply every step that can be used. The others come with what the LLM wrote."""
    steps, discarded = [], []
    for raw in raw_steps:
        try:
            steps.append(plan.apply(raw))
        except (_Rejected, UnknownName, PatchError) as exc:
            discarded.append((raw, Discarded(_describe(raw), str(exc))))
    return steps, discarded


def _half_done(steps: list[Step], discarded: list[tuple[dict, Discarded]]) -> bool:
    """Tell whether only one half of a swap written as two steps was accepted."""
    actions = {s.action for s in steps}
    failed = {raw["action"] for raw, _ in discarded}
    removed = {s.block.casefold() for s in steps if s.action == "remove"}
    returning = {
        _clean(raw["new_block"] or "").casefold()
        for raw, _ in discarded
        if raw["action"] == "replace"
    }
    return (
        ("remove" in actions and "add" in failed)
        or ("add" in actions and "remove" in failed)
        or bool(removed & returning)
    )


def check_reply(data: Any, request: AdviceRequest, catalog: Catalog) -> Advice:
    """Return the usable part of the plan. Raises `AdviceError` if it does not have its shape."""
    try:
        plan = _Plan(request, catalog)
        steps, discarded = _apply_all(plan, data["steps"])
        if _half_done(steps, discarded):
            reasons = {id(raw): d for raw, d in discarded}
            plan = _Plan(request, catalog, separate=False)
            steps, discarded = _apply_all(plan, data["steps"])
            # What was already wrong keeps its own reason.
            discarded = [(raw, reasons.get(id(raw), d)) for raw, d in discarded]
        summary = _clean(data["summary"])
        cautions = tuple(_clean(c) for c in data["cautions"])
    except (KeyError, TypeError, AttributeError) as exc:
        raise AdviceError("La respuesta no tiene la forma esperada. Vuelve a intentarlo.") from exc
    return Advice(
        summary,
        tuple(steps),
        tuple(d for _, d in discarded),
        cautions,
        tuple(plan.chain),
        plan.warnings(),
    )
