"""Shape of a song sheet: dataclasses and validation with field paths. No files, no advice."""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypeVar

SONG_VERSION = "1.0"
CHANNELS = ("Clean", "Drive")
STRINGS = 6
MAX_SLOT = 99
_NATURALS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_STANDARD = (4, 9, 2, 7, 11, 4)  # E A D G B E
_DROP_D = (2, 9, 2, 7, 11, 4)
# Semitones above standard, modulo 12, of tunings that move every string the same amount.
_SHIFTS = {
    0: "estándar",
    11: "medio tono abajo",
    10: "un tono abajo",
    9: "un tono y medio abajo",
    8: "dos tonos abajo",
    1: "medio tono arriba",
    2: "un tono arriba",
}

T = TypeVar("T")


@dataclass(frozen=True)
class Issue:
    """Something found in a sheet. Only the `error` level makes it invalid."""

    level: str  # "error", "warning" or "info"
    path: str  # field, e.g. patches[0].chain[2].params
    message: str
    rule: str | None = None  # L-NN for the assembly rules


@dataclass(frozen=True)
class Tempo:
    from_measure: int
    bpm: float


@dataclass(frozen=True)
class Source:
    url: str
    note: str


@dataclass(frozen=True)
class Amp:
    """The real amplifier. Its controls are free-form: each amp has its own."""

    model: str
    channel: str
    controls: dict[str, float]


@dataclass(frozen=True)
class Block:
    block: str
    params: dict[str, float | str]


@dataclass(frozen=True)
class Tweak:
    condition: str
    action: str


@dataclass(frozen=True)
class SongPatch:
    id: str
    name: str
    amp: Amp
    chain: tuple[Block, ...]
    slot: int | None = None
    role: str | None = None
    pickup: str | None = None
    tweaks: tuple[Tweak, ...] = ()
    lint_ignore: dict[str, str] | None = None  # rule -> reason


@dataclass(frozen=True)
class Song:
    title: str
    artist: str
    tuning: tuple[str, ...]  # from the 6th to the 1st string
    patches: tuple[SongPatch, ...]
    tempo: tuple[Tempo, ...] = ()
    sources: tuple[Source, ...] = ()
    technique: tuple[str, ...] = ()
    status: dict[str, bool] | None = None
    firmware: str | None = None


def pitch_class(note: str) -> int | None:
    """Return the semitone (0-11) of a note such as `Eb` or `D#`, or None if it is not one."""
    if not re.fullmatch(r"[A-G][#b]?", note):
        return None
    return (_NATURALS[note[0]] + {"#": 1, "b": -1}.get(note[1:], 0)) % 12


def tuning_name(tuning: tuple[str, ...]) -> str:
    """Return the usual name of a tuning, or its notes. Sharps and flats are equivalent."""
    pitches = tuple(pitch_class(n) for n in tuning)
    if pitches == _DROP_D:
        return "drop D"
    shifts = {(p - s) % 12 for p, s in zip(pitches, _STANDARD, strict=True)}
    name = _SHIFTS.get(shifts.pop()) if len(shifts) == 1 else None
    return name or " ".join(tuning)


class _Reader:
    """Read typed values and collect one error per wrong field, instead of stopping."""

    def __init__(self) -> None:
        self.errors: list[Issue] = []

    def error(self, path: str, message: str) -> None:
        self.errors.append(Issue("error", path, message))

    def fields(
        self, value: Any, path: str, required: tuple[str, ...], optional: tuple[str, ...] = ()
    ) -> _Fields:
        """Open an object with a closed list of fields."""
        data = self.mapping(value, path)
        prefix = f"{path}." if path else ""
        if isinstance(value, dict):
            for name in required:
                if name not in data:
                    self.error(prefix + name, "campo obligatorio")
            for name in data:
                if name not in required + optional:
                    self.error(prefix + str(name), "campo no admitido")
        return _Fields(self, data, prefix)

    def mapping(self, value: Any, path: str) -> dict:
        if isinstance(value, dict):
            return value
        self.error(path or "(raíz)", "debe ser un objeto {…}")
        return {}

    def text(self, value: Any, path: str) -> str:
        if isinstance(value, str) and value.strip():
            return value
        self.error(path, "debe ser un texto no vacío")
        return ""

    def number(self, value: Any, path: str) -> float:
        # json reads NaN, Infinity and integers of any size, and bool is an int in Python.
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            try:
                if math.isfinite(value):
                    return value
            except OverflowError:
                pass
        self.error(path, "debe ser un número")
        return 0

    def integer(self, value: Any, path: str, low: int, high: int | None = None) -> int:
        whole = isinstance(value, int) and not isinstance(value, bool)
        if whole and value >= low and (high is None or value <= high):
            return value
        limits = f"de {low} a {high}" if high is not None else f"mayor o igual a {low}"
        self.error(path, f"debe ser un número entero {limits}")
        return low

    def items(self, value: Any, path: str, read: Callable[[Any, str], T]) -> tuple[T, ...]:
        if isinstance(value, list):
            return tuple(read(item, f"{path}[{i}]") for i, item in enumerate(value))
        self.error(path, "debe ser una lista […]")
        return ()

    def table(self, value: Any, path: str, read: Callable[[Any, str], T]) -> dict[str, T]:
        """Read an object with free names, such as the controls of an amp."""
        return {k: read(v, f"{path}.{k}") for k, v in self.mapping(value, path).items()}


class _Fields:
    """Fields of an object that is already open. A missing field returns the default value."""

    def __init__(self, reader: _Reader, data: dict, prefix: str) -> None:
        self._reader, self._data, self._prefix = reader, data, prefix

    def get(self, name: str, read: Callable[..., T], default: Any = None, *args: Any) -> T:
        if name not in self._data:
            return default
        return read(self._data[name], self._prefix + name, *args)


def _tuning(r: _Reader, value: Any, path: str) -> tuple[str, ...]:
    notes = r.items(value, path, r.text)
    if isinstance(value, list) and len(notes) != STRINGS:
        r.error(path, f"debe tener {STRINGS} notas, de la 6ª a la 1ª cuerda")
    for i, note in enumerate(notes):
        if note and pitch_class(note) is None:
            r.error(f"{path}[{i}]", f"'{note}' no es una nota. Usa A a G con # o b, p. ej. Eb")
    return notes


def _tempo(r: _Reader, value: Any, path: str) -> tuple[Tempo, ...]:
    def read(item: Any, where: str) -> Tempo:
        f = r.fields(item, where, ("from_measure", "bpm"))
        bpm = f.get("bpm", r.number, 1)
        if bpm <= 0:
            r.error(f"{where}.bpm", "debe ser mayor que 0")
        return Tempo(f.get("from_measure", r.integer, 1, 1), bpm)

    changes = r.items(value, path, read)
    for i in range(1, len(changes)):
        if changes[i].from_measure <= changes[i - 1].from_measure:
            r.error(f"{path}[{i}].from_measure", "debe ser posterior al cambio anterior")
    return changes


def _source(r: _Reader, value: Any, path: str) -> Source:
    f = r.fields(value, path, ("url",), ("note",))
    url = f.get("url", r.text, "")
    if url and not re.match(r"https?://\S+$", url):
        r.error(f"{path}.url", "debe ser un enlace http o https")
    return Source(url, f.get("note", r.text, ""))


def _amp(r: _Reader, value: Any, path: str) -> Amp:
    f = r.fields(value, path, ("model", "channel", "controls"))
    channel = f.get("channel", r.text, "")
    if channel and channel not in CHANNELS:
        r.error(f"{path}.channel", f"debe ser {' o '.join(CHANNELS)}")
    controls = f.get("controls", r.table, {}, r.number)
    return Amp(f.get("model", r.text, ""), channel, controls)


def _block(r: _Reader, value: Any, path: str) -> Block:
    def param(item: Any, where: str) -> float | str:
        return r.text(item, where) if isinstance(item, str) else r.number(item, where)

    f = r.fields(value, path, ("block", "params"))
    return Block(f.get("block", r.text, ""), f.get("params", r.table, {}, param))


def _tweak(r: _Reader, value: Any, path: str) -> Tweak:
    f = r.fields(value, path, ("if", "then"))
    return Tweak(f.get("if", r.text, ""), f.get("then", r.text, ""))


def _ignored(r: _Reader, value: Any, path: str) -> dict[str, str]:
    def read(item: Any, where: str) -> tuple[str, str]:
        f = r.fields(item, where, ("rule", "reason"))
        rule = f.get("rule", r.text, "")
        if rule and not re.fullmatch(r"L-\d\d", rule):
            r.error(f"{where}.rule", "debe ser el código de un aviso, p. ej. L-01")
        return rule, f.get("reason", r.text, "")

    return dict(r.items(value, path, read))


def _patch(r: _Reader, value: Any, path: str) -> SongPatch:
    f = r.fields(
        value,
        path,
        ("id", "name", "amp", "chain"),
        ("slot", "role", "pickup", "tweaks", "lint_ignore"),
    )
    return SongPatch(
        id=f.get("id", r.text, ""),
        name=f.get("name", r.text, ""),
        amp=f.get("amp", lambda v, p: _amp(r, v, p), Amp("", "", {})),
        chain=f.get("chain", r.items, (), lambda v, p: _block(r, v, p)),
        slot=f.get("slot", r.integer, None, 0, MAX_SLOT),
        role=f.get("role", r.text),
        pickup=f.get("pickup", r.text),
        tweaks=f.get("tweaks", r.items, (), lambda v, p: _tweak(r, v, p)),
        lint_ignore=f.get("lint_ignore", lambda v, p: _ignored(r, v, p), {}),
    )


def _patches(r: _Reader, value: Any, path: str) -> tuple[SongPatch, ...]:
    patches = r.items(value, path, lambda v, p: _patch(r, v, p))
    if value == []:
        r.error(path, "debe tener al menos un patch")
    seen: set[str] = set()
    for i, patch in enumerate(patches):
        if patch.id and patch.id in seen:
            r.error(f"{path}[{i}].id", f"'{patch.id}' está repetido")
        seen.add(patch.id)
    return patches


def _flag(r: _Reader, value: Any, path: str) -> bool:
    if not isinstance(value, bool):
        r.error(path, "debe ser true o false")
    return bool(value)


def read_song(data: Any) -> tuple[Song | None, list[Issue]]:
    """Read the JSON of a sheet. Returns the song, or None and every error found."""
    r = _Reader()
    f = r.fields(
        data,
        "",
        ("song_version", "title", "artist", "tuning", "patches"),
        ("tempo", "sources", "technique", "status", "firmware"),
    )
    version = f.get("song_version", r.text, "")
    if version and version != SONG_VERSION:
        r.error("song_version", f"'{version}' no se admite. La versión actual es {SONG_VERSION}")
    song = Song(
        title=f.get("title", r.text, ""),
        artist=f.get("artist", r.text, ""),
        tuning=f.get("tuning", lambda v, p: _tuning(r, v, p), ()),
        patches=f.get("patches", lambda v, p: _patches(r, v, p), ()),
        tempo=f.get("tempo", lambda v, p: _tempo(r, v, p), ()),
        sources=f.get("sources", r.items, (), lambda v, p: _source(r, v, p)),
        technique=f.get("technique", r.items, (), r.text),
        status=f.get("status", r.table, {}, lambda v, p: _flag(r, v, p)),
        firmware=f.get("firmware", r.text),
    )
    return (None if r.errors else song), r.errors
