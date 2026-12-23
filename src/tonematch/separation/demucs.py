"""Separate the guitar with Demucs. The only module that knows its API.

Demucs and PyTorch are optional and heavy, so they are imported only when a song is
separated.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from tonematch.separation.stem import SeparationError, Stem

MODEL = "htdemucs_6s"  # the only Demucs model with a guitar track
SOURCE = "guitar"
# No random time shift: the same song always gives the same guitar.
SHIFTS = 0

INSTALL_HINT = (
    "Para separar canciones hace falta Demucs 4.1 o posterior. "
    'Instálalo con: pip install -e ".[separate]"'
)
LOAD_ERROR = "Demucs está instalado, pero no se puede cargar. Revisa la instalación de PyTorch"


def separate_guitar(path: Path) -> Stem:
    """Return the guitar of the song at `path`, in stereo.

    The first call downloads the model. Raises `SeparationError` if Demucs is missing, the
    model cannot be loaded or the song cannot be read.
    """
    try:
        from demucs.api import LoadAudioError, Separator
    except ModuleNotFoundError as exc:
        if exc.name in ("demucs", "demucs.api"):  # demucs.api is missing before 4.1
            raise SeparationError(INSTALL_HINT) from exc
        raise SeparationError(f"{LOAD_ERROR} ({exc}).") from exc
    except (ImportError, OSError, RuntimeError) as exc:  # e.g. a native library of PyTorch
        raise SeparationError(f"{LOAD_ERROR} ({exc}).") from exc

    try:
        separator = Separator(model=MODEL, shifts=SHIFTS, progress=True)
    # Loading downloads files, so it fails in many ways: network, disk, damaged file.
    except Exception as exc:
        raise SeparationError(
            f"No se pudo cargar el modelo {MODEL} de Demucs ({exc}). "
            "La primera vez hace falta conexión a internet para descargarlo."
        ) from exc

    try:
        _, stems = separator.separate_audio_file(path)
    except LoadAudioError as exc:
        raise SeparationError(f"{path.name}: no se pudo leer la canción ({exc}).") from exc
    # Not only a full memory: Demucs lets errors of its readers escape, such as the
    # IndexError of a video without sound.
    except Exception as exc:
        raise SeparationError(f"{path.name}: falló la separación ({exc}).") from exc
    guitar = np.asarray(stems[SOURCE].cpu(), dtype=np.float32).T
    if not np.isfinite(guitar).all():  # one invalid sample in the song spoils every track
        raise SeparationError(
            f"{path.name}: la canción tiene muestras no válidas. Expórtala de nuevo."
        )
    return Stem(guitar, separator.samplerate)
