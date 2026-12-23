"""Rules of the practice tab format (F0012, R-01 and R-02).

The browser applies the same rules in `web/static/js/practice/schema.js`. The files in
`examples/tabs/invalid/` keep both versions in step: a change here goes there too.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from typing import Any

TAB_VERSION = "1.0"
SLOTS_PER_BEAT = 4  # the grid is in sixteenth notes
BEATS = {"4/4": 4, "3/4": 3, "2/4": 2}
DEFAULT_TIME = "4/4"
STRINGS = 6
MIN_BPM, MAX_BPM = 20, 400  # tempos written in the tab, not the range of the control
SLIDES = ("in", "out_down", "out_up")
FLAGS = ("mute", "tie", "legato_next", "vibrato")

TAB_FIELDS = (
    "tab_version",
    "title",
    "artist",
    "tuning",
    "base_bpm",
    "tracks",
    "sections",
    "measures",
)
TRACK_FIELDS = ("id", "name")
SECTION_FIELDS = ("name", "from", "to", "tracks")
MEASURE_FIELDS = ("number", "time", "bpm", "notes")
NOTE_FIELDS = ("track", "slot", "frets", *FLAGS, "grace", "slide", "hint")

NOTE_NAME = re.compile(r"[A-G][#b]?")
FRET = re.compile(r"[0-9]{1,2}|x")
GRACE = re.compile(r"[0-9]{1,2}")


@dataclass(frozen=True)
class TabError:
    """A problem in a tab. `path` is the field, such as `measures[3].notes[2].slot`."""

    path: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}: {self.message}" if self.path else self.message


def _is_int(value: Any) -> bool:
    # JSON does not tell 1.0 from 1, and in Python True is an int.
    return not isinstance(value, bool) and (
        isinstance(value, int) or (isinstance(value, float) and value.is_integer())
    )


def _is_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _is_bpm(value: Any) -> bool:
    is_number = isinstance(value, int | float) and not isinstance(value, bool)
    return is_number and MIN_BPM <= value <= MAX_BPM


def _is_filled_list(value: Any) -> bool:
    return isinstance(value, list) and len(value) > 0


def _is_flag(value: Any) -> bool:
    return isinstance(value, bool)


def _is_time(value: Any) -> bool:
    return isinstance(value, str) and value in BEATS


def _is_slide(value: Any) -> bool:
    return isinstance(value, str) and value in SLIDES


def _is_grace(value: Any) -> bool:
    return isinstance(value, str) and bool(GRACE.fullmatch(value))


class _Checker:
    """Collects the errors of one tab while it walks through it."""

    def __init__(self) -> None:
        self.errors: list[TabError] = []

    def add(self, path: str, message: str) -> None:
        self.errors.append(TabError(path, message))

    def known(self, data: dict, fields: tuple[str, ...], prefix: str = "") -> None:
        """Report the fields that the format does not have: a typo would lose its effect."""
        for key in data:
            if key not in fields:
                self.add(prefix + key, "campo no admitido")

    def field(
        self,
        data: dict,
        key: str,
        valid: Callable[[Any], bool],
        message: str,
        *,
        prefix: str = "",
        required: bool = False,
    ) -> bool:
        """Check one field and tell whether it is there and valid."""
        if key not in data:
            if required:
                self.add(prefix + key, "falta este campo")
            return False
        if not valid(data[key]):
            self.add(prefix + key, message)
            return False
        return True

    def items(self, data: dict, key: str) -> Iterator[tuple[str, dict]]:
        """Yield the objects of a list with their paths; what is not an object is an error."""
        for i, item in enumerate(data[key]):
            path = f"{key}[{i}]"
            if isinstance(item, dict):
                yield path, item
            else:
                self.add(path, "debe ser un objeto")

    def tab(self, data: dict) -> None:
        self.known(data, TAB_FIELDS)
        self.field(
            data,
            "tab_version",
            lambda v: v == TAB_VERSION,
            f'versión no admitida; usa "{TAB_VERSION}"',
            required=True,
        )
        self.field(data, "title", _is_text, "debe ser un texto", required=True)
        self.field(data, "artist", _is_text, "debe ser un texto")
        self.tuning(data)
        bpm_message = f"debe ser un número entre {MIN_BPM} y {MAX_BPM}"
        self.field(data, "base_bpm", _is_bpm, bpm_message, required=True)
        tracks = self.tracks(data)
        count = self.measures(data, tracks, bpm_message)
        if count:
            self.sections(data, tracks, count)

    def tuning(self, data: dict) -> None:
        message = "debe tener 6 notas, de la 6ª a la 1ª cuerda"
        if not self.field(
            data,
            "tuning",
            lambda v: isinstance(v, list) and len(v) == STRINGS,
            message,
            required=True,
        ):
            return
        for i, name in enumerate(data["tuning"]):
            if not (isinstance(name, str) and NOTE_NAME.fullmatch(name)):
                self.add(f"tuning[{i}]", "debe ser una nota de A a G, con # o b si hace falta")

    def tracks(self, data: dict) -> set[str]:
        ids: set[str] = set()
        if not self.field(
            data, "tracks", _is_filled_list, "debe tener al menos una guitarra", required=True
        ):
            return ids
        for path, track in self.items(data, "tracks"):
            prefix = f"{path}."
            self.known(track, TRACK_FIELDS, prefix)
            self.field(track, "name", _is_text, "debe ser un texto", prefix=prefix, required=True)
            if self.field(track, "id", _is_text, "debe ser un texto", prefix=prefix, required=True):
                if track["id"] in ids:
                    self.add(f"{prefix}id", "está repetido")
                ids.add(track["id"])
        return ids

    def measures(self, data: dict, tracks: set[str], bpm_message: str) -> int:
        """Check the measures and return how many there are."""
        if not self.field(
            data, "measures", _is_filled_list, "debe tener al menos un compás", required=True
        ):
            return 0
        for i, item in enumerate(data["measures"]):
            path = f"measures[{i}]"
            if not isinstance(item, dict):
                self.add(path, "debe ser un objeto")
                continue
            prefix = f"{path}."
            self.known(item, MEASURE_FIELDS, prefix)
            self.field(
                item,
                "number",
                lambda v, n=i + 1: _is_int(v) and v == n,
                f"debe ser {i + 1}: los compases van seguidos desde 1",
                prefix=prefix,
                required=True,
            )
            self.field(item, "time", _is_time, "debe ser 4/4, 3/4 o 2/4", prefix=prefix)
            self.field(item, "bpm", _is_bpm, bpm_message, prefix=prefix)
            if self.field(
                item, "notes", lambda v: isinstance(v, list), "debe ser una lista", prefix=prefix
            ):
                self.notes(item, prefix, tracks)
        return len(data["measures"])

    def notes(self, measure: dict, prefix: str, tracks: set[str]) -> None:
        time = measure.get("time", DEFAULT_TIME)
        beats = BEATS[time if _is_time(time) else DEFAULT_TIME]
        last = beats * SLOTS_PER_BEAT - 1
        used: set[tuple[str, int]] = set()
        for i, note in enumerate(measure["notes"]):
            path = f"{prefix}notes[{i}]"
            if not isinstance(note, dict):
                self.add(path, "debe ser un objeto")
                continue
            inner = f"{path}."
            self.known(note, NOTE_FIELDS, inner)
            has_track = self.field(
                note,
                "track",
                lambda v: _is_text(v) and v in tracks,
                "no está en tracks",
                prefix=inner,
                required=True,
            )
            has_slot = self.field(
                note, "slot", _is_int, "debe ser un número entero", prefix=inner, required=True
            )
            if has_slot and not 0 <= note["slot"] <= last:
                self.add(f"{inner}slot", f"fuera del compás (0-{last})")
            elif has_slot and has_track:
                key = (note["track"], int(note["slot"]))
                if key in used:
                    self.add(f"{inner}slot", "ya hay una nota ahí; junta los trastes en frets")
                used.add(key)
            self.frets(note, inner)
            for flag in FLAGS:
                self.field(note, flag, _is_flag, "debe ser true o false", prefix=inner)
            self.field(note, "grace", _is_grace, 'debe ser un traste, como "5"', prefix=inner)
            self.field(note, "slide", _is_slide, "debe ser in, out_down o out_up", prefix=inner)
            self.field(note, "hint", _is_text, "debe ser un texto", prefix=inner)

    def frets(self, note: dict, prefix: str) -> None:
        message = "debe tener al menos un par [cuerda, traste]"
        if not self.field(note, "frets", _is_filled_list, message, prefix=prefix, required=True):
            return
        used: set[int] = set()
        for i, pair in enumerate(note["frets"]):
            path = f"{prefix}frets[{i}]"
            if not (isinstance(pair, list) and len(pair) == 2):
                self.add(path, "debe ser un par [cuerda, traste]")
                continue
            string, fret = pair
            if not (_is_int(string) and 1 <= string <= STRINGS):
                self.add(path, f"la cuerda debe estar entre 1 y {STRINGS}")
            elif string in used:
                self.add(path, f"la cuerda {int(string)} está repetida")
            else:
                used.add(string)
            if not (isinstance(fret, str) and FRET.fullmatch(fret)):
                self.add(path, 'el traste debe ser un texto, como "3" o "x"')

    def sections(self, data: dict, tracks: set[str], count: int) -> None:
        if not self.field(data, "sections", _is_filled_list, "debe tener al menos una sección"):
            return
        # The sections split the song: a measure outside all of them could not be reached.
        start = 1
        for path, section in self.items(data, "sections"):
            if start > count:
                self.add(path, f"sobra: la tab termina en el compás {count}")
                return
            prefix = f"{path}."
            self.known(section, SECTION_FIELDS, prefix)
            self.field(section, "name", _is_text, "debe ser un texto", prefix=prefix, required=True)
            self.field(
                section,
                "from",
                lambda v, n=start: _is_int(v) and v == n,
                f"debe ser {start}: las secciones van seguidas desde el compás 1",
                prefix=prefix,
                required=True,
            )
            valid_end = self.field(
                section,
                "to",
                lambda v, n=start: _is_int(v) and n <= v <= count,
                f"debe ser un compás entre {start} y {count}",
                prefix=prefix,
                required=True,
            )
            self.section_tracks(section, prefix, tracks)
            if not valid_end:
                return  # what follows depends on where this one ends
            start = int(section["to"]) + 1
        if start <= count:
            self.add("sections", f"faltan compases: del {start} al {count}")

    def section_tracks(self, section: dict, prefix: str, tracks: set[str]) -> None:
        message = "debe tener al menos una guitarra"
        if not self.field(section, "tracks", _is_filled_list, message, prefix=prefix):
            return
        for i, track in enumerate(section["tracks"]):
            path = f"{prefix}tracks[{i}]"
            if not (isinstance(track, str) and track in tracks):
                self.add(path, "no está en tracks")
            elif track in section["tracks"][:i]:
                self.add(path, "está repetido")


def validate_tab(data: Any) -> list[TabError]:
    """Return the problems of a tab already read from JSON; empty if it is valid."""
    checker = _Checker()
    if isinstance(data, dict):
        checker.tab(data)
    else:
        checker.add("", "la tab debe ser un objeto JSON")
    return checker.errors
