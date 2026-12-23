"""Song sheets in the web interface (F0013): JSON of the list, the start and saving changes.

The browser names a sheet, never a path: only the sheets in the folder can be read or changed.
"""

from __future__ import annotations

import json
from pathlib import Path

from tonematch.service import SongStart, apply_to_song, list_songs, song_start
from tonematch.songs.apply import ApplyError
from tonematch.songs.io import SongFileError, sheet_files, songs_dir

SONG_ERRORS = (SongFileError, ApplyError)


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
        valid.append({"name": name, "title": song.title, "artist": song.artist, "patches": patches})
    return {"songs": valid, "invalid": invalid}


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
