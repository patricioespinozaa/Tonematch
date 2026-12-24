"""Song sheets in the web interface (F0013, F0015): JSON of the list, of one sheet and of edits.

The browser names a sheet, never a path: only the sheets in the folder can be read or changed.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from tonematch.catalog.loader import Catalog, UnknownName, load_catalog
from tonematch.service import (
    OpenSong,
    SongStart,
    add_song,
    apply_to_song,
    edit_song,
    list_songs,
    open_song,
    song_start,
)
from tonematch.songs.apply import ApplyError
from tonematch.songs.io import SongFileError, read_text, sheet_files, songs_dir, text_version
from tonematch.songs.lint import block_role
from tonematch.songs.model import Block, Issue, SongPatch, tuning_name

SONG_ERRORS = (SongFileError, ApplyError)
ROLE_NAMES = {
    "dynamics": "dinámica",
    "gate": "puerta de ruido",
    "filter": "filtro",
    "drive": "distorsión",
    "amp": "simulador de ampli",
    "cabinet": "gabinete",
    "modulation": "modulación",
    "simulator": "simulador de guitarra",
    "pitch": "afinación",
    "sfx": "efecto especial",
    "delay": "delay",
    "reverb": "reverb",
    "pedal": "pedal de expresión",
}
BAR_RANGE = (0, 100)  # only these parameters are drawn as a bar


def _path(name: object, folder: Path | None) -> Path:
    for path in sheet_files(folder):
        if path.stem == name:
            return path
    raise SongFileError(f"No encuentro la ficha {name} en {songs_dir(folder)}.")


def songs_payload(folder: Path | None) -> dict:
    """Return the sheets that can be used and the names of the ones that are not valid."""
    valid, invalid = [], []
    for name, result in list_songs(folder):
        if result.song is None:
            invalid.append(name)
            continue
        song = result.song
        patches = [
            {
                "id": p.id,
                "name": p.name,
                "slot": p.slot,
                "amp": f"{p.amp.model} · {p.amp.channel}",
                "chain": [b.block for b in p.chain],
            }
            for p in song.patches
        ]
        valid.append(
            {
                "name": name,
                "version": text_version(read_text(_path(name, folder))),
                "title": song.title,
                "artist": song.artist,
                "tuning": tuning_name(song.tuning),
                "patches": patches,
            }
        )
    return {"songs": valid, "invalid": invalid, "folder": _shown_folder(folder)}


def _shown_folder(folder: Path | None) -> str:
    path = songs_dir(folder)
    try:
        return (Path("~") / path.relative_to(Path.home())).as_posix()
    except ValueError:  # it is not in the home folder
        return str(path)


def _block(block: Block, catalog: Catalog) -> dict:
    try:
        effect = catalog.find_effect(block.block)
    except UnknownName:
        effect = None
    params = []
    for name, value in block.params.items():
        percent = None
        if effect and not isinstance(value, str) and BAR_RANGE[0] <= value <= BAR_RANGE[1]:
            try:
                in_bar = catalog.find_param(effect, name).range == BAR_RANGE
            except UnknownName:
                in_bar = False
            percent = value if in_bar else None
        params.append({"name": name, "value": value, "percent": percent})
    role = ROLE_NAMES.get(block_role(effect)) if effect else None
    return {"block": block.block, "role": role, "params": params}


def _patch(patch: SongPatch, catalog: Catalog) -> dict:
    # Pairs and not objects: JavaScript moves the keys that look like numbers.
    controls = [{"name": k, "value": v} for k, v in patch.amp.controls.items()]
    return {
        "id": patch.id,
        "name": patch.name,
        "slot": patch.slot,
        "role": patch.role,
        "pickup": patch.pickup,
        "amp": {"model": patch.amp.model, "channel": patch.amp.channel, "controls": controls},
        "chain": [_block(b, catalog) for b in patch.chain],
        "tweaks": [{"if": t.condition, "then": t.action} for t in patch.tweaks],
    }


def _issue(issue: Issue) -> dict:
    match = re.match(r"patches\[(\d+)\]", issue.path)
    return {
        "level": issue.level,
        "rule": issue.rule,
        "path": issue.path,
        "message": issue.message,
        "patch": int(match[1]) if match else None,
    }


def _sheet(name: str, opened: OpenSong) -> dict:
    song, catalog = opened.result.song, load_catalog()
    return {
        "name": name,
        "version": opened.version,
        "text": opened.text,
        "issues": [_issue(i) for i in opened.result.issues],
        "song": song
        and {
            "title": song.title,
            "artist": song.artist,
            "tuning": {"name": tuning_name(song.tuning), "notes": " ".join(song.tuning)},
            "tempo": [{"from_measure": t.from_measure, "bpm": t.bpm} for t in song.tempo],
            "technique": list(song.technique),
            "sources": [{"url": s.url, "note": s.note} for s in song.sources],
            "max_blocks": catalog.max_effects,
            "patches": [_patch(p, catalog) for p in song.patches],
        },
    }


def sheet_payload(name: object, folder: Path | None) -> dict:
    """Return one sheet, valid or not: its text, its errors or warnings, and its setup."""
    path = _path(name, folder)
    return _sheet(path.stem, open_song(path))


def _texts(body: bytes, *names: str) -> list[str]:
    """Return the text fields of a request."""
    try:
        data = json.loads(body)
        values = [data[name] for name in names]
    except (ValueError, KeyError, TypeError, RecursionError):
        values = [None]
    if not all(isinstance(v, str) for v in values):
        raise SongFileError("No se entendió el pedido sobre la ficha.")
    return values


def new_payload(body: bytes, folder: Path | None) -> dict:
    """Create the sheet of a song. `body`: `{"title", "artist"}`."""
    title, artist = _texts(body, "title", "artist")
    return {"name": add_song(title, artist, folder).stem}


def save_payload(body: bytes, folder: Path | None) -> dict:
    """Save the edited text of a sheet. `body`: `{"name", "version", "text"}`.

    With errors in the text, `saved` is false and only the errors come back.
    """
    name, version, text = _texts(body, "name", "version", "text")
    path = _path(name, folder)
    result = edit_song(path, text, version)
    if result.song is None:
        return {"saved": False, "issues": [_issue(i) for i in result.issues]}
    return {"saved": True, **_sheet(name, open_song(path))}


def start_from(fields: dict[str, str], folder: Path | None) -> SongStart | None:
    """Return the sheet chosen in the comparison form, or None."""
    name = fields.get("song")
    if not name:
        return None
    return song_start(_path(name, folder), fields.get("song_patch") or None)


def apply_payload(body: bytes, folder: Path | None) -> dict:
    """Save the applied suggestions of a report. `body`: `{"song", "report", "changes"}`."""
    try:
        data = json.loads(body)
        name, report, changes = data["song"], data["report"], data["changes"]
    except (ValueError, KeyError, TypeError, RecursionError) as exc:
        raise ApplyError("No se entendió el pedido de guardar la ficha.") from exc
    whole = isinstance(changes, list) and all(type(n) is int for n in changes)
    if not whole or not isinstance(report, dict):
        raise ApplyError("No se entendió el pedido de guardar la ficha.")
    result = apply_to_song(_path(name, folder), report=report, numbers=changes)
    return {"saved": result.saved, "skipped": result.skipped}
