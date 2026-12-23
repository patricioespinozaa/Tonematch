"""Store separated guitars, so that each song is separated once.

An entry is identified by the content of the song and the model. It does not know which
model runs: it receives the function that separates.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
from collections.abc import Callable
from pathlib import Path

import numpy as np

from tonematch.separation.stem import SeparationError, Stem

CHUNK_BYTES = 1 << 20
DEFAULT_DIR = Path.home() / ".tonematch" / "separated"


def write_audio(path: Path, stem: Stem) -> None:
    """Write `stem` in 24 bits, in the format of the extension of `path`.

    If a peak exceeds full scale, the whole stem is lowered instead of clipped: clipping would
    look like saturation in the analysis.
    """
    import soundfile as sf  # here, because audio/io.py lets WAV comparisons run without it

    peak = float(np.max(np.abs(stem.samples), initial=0.0))
    samples = stem.samples / peak if peak > 1.0 else stem.samples
    sf.write(path, samples, stem.sample_rate, subtype="PCM_24")


def entry_path(song: Path, model: str, folder: Path) -> Path:
    """Return where the guitar of `song` is stored, whether or not it exists yet."""
    digest = hashlib.sha256()
    with song.open("rb") as file:
        while chunk := file.read(CHUNK_BYTES):
            digest.update(chunk)
    return folder / f"{digest.hexdigest()}-{model}.flac"


def check_song(song: Path) -> None:
    """Raise `SeparationError` if `song` does not exist or cannot be opened."""
    if not song.is_file():
        raise SeparationError(f"No existe el archivo: {song}")
    try:
        song.open("rb").close()
    except OSError as exc:
        raise SeparationError(f"{song.name}: no se pudo leer la canción ({exc}).") from exc


def _decoded_frames(entry: Path) -> int:
    """Return how many frames of `entry` can be read, or 0 if it is missing or damaged.

    The whole file is decoded, because the header of a truncated file still looks right.
    """
    import soundfile as sf

    if not entry.is_file():
        return 0
    try:
        with sf.SoundFile(entry) as file:
            frames = sum(len(block) for block in file.blocks(CHUNK_BYTES, dtype="float32"))
            return frames if frames == file.frames else 0
    except (OSError, RuntimeError):
        return 0


def get_or_separate(
    song: Path, model: str, separate: Callable[[Path], Stem], folder: Path | None = None
) -> Path:
    """Return the path of the cached guitar of `song`, calling `separate` if there is none.

    Raises `SeparationError` if the song cannot be read or the guitar cannot be stored.
    """
    check_song(song)
    try:
        entry = entry_path(song, model, folder or DEFAULT_DIR)
    except OSError as exc:
        raise SeparationError(f"{song.name}: no se pudo leer la canción ({exc}).") from exc
    if _decoded_frames(entry):
        return entry

    stem = separate(song)
    # Written under another name and then renamed: an interrupted run leaves no entry.
    temporary = None
    try:
        entry.parent.mkdir(parents=True, exist_ok=True)
        handle, name = tempfile.mkstemp(suffix=".flac", dir=entry.parent)
        os.close(handle)
        temporary = Path(name)
        write_audio(temporary, stem)
        # libsndfile does not report a disk that fills up while it closes the file.
        if _decoded_frames(temporary) != len(stem.samples):
            raise OSError("el archivo quedó incompleto")
        temporary.replace(entry)
    except (OSError, RuntimeError) as exc:  # soundfile raises RuntimeError
        raise SeparationError(f"No se pudo guardar la guitarra en {entry.parent} ({exc}).") from exc
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return entry


def export(entry: Path, out: Path) -> None:
    """Copy a cached guitar to `out`, converting it to the format of its extension.

    Raises `SeparationError` if it cannot be written.
    """
    import soundfile as sf

    try:
        samples, sample_rate = sf.read(entry, dtype="float32", always_2d=True)
        write_audio(out, Stem(samples, sample_rate))
    except (OSError, RuntimeError) as exc:
        raise SeparationError(f"No se pudo guardar {out} ({exc}).") from exc
