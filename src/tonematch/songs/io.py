"""Files of the song sheets: folder, names, reading and creation. It does not validate them."""

from __future__ import annotations

import json
import os
import re
from importlib import resources
from pathlib import Path
from typing import Any

DEFAULT_DIR = Path.home() / ".tonematch" / "songs"
DIR_VARIABLE = "TONEMATCH_SONGS_DIR"
_SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class SongFileError(ValueError):
    """The sheet cannot be read or created."""


def songs_dir(folder: str | Path | None = None) -> Path:
    """Return the sheets folder: the argument, the environment variable or the default."""
    return Path(folder or os.environ.get(DIR_VARIABLE) or DEFAULT_DIR).expanduser()


def sheet_path(target: str | Path, folder: str | Path | None = None) -> Path:
    """Return the path of a sheet given by name, inside the folder, or by path."""
    in_folder = songs_dir(folder) / f"{target}.json"
    if _SLUG.fullmatch(str(target)):
        return in_folder
    path = Path(target).expanduser()
    if len(path.parts) == 1 and not path.exists():
        # A name from `song list` that is not a slug, or a file name such as loser.json.
        for candidate in (in_folder, songs_dir(folder) / path):
            if candidate.is_file():
                return candidate
    return path


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    data = dict(pairs)
    if len(data) < len(pairs):
        keys = [key for key, _ in pairs]
        repeated = next(key for key in keys if keys.count(key) > 1)
        raise SongFileError(f"el campo '{repeated}' está repetido en el mismo objeto")
    return data


def read_sheet(path: Path) -> Any:
    """Return the JSON of a sheet, without checking its shape."""
    try:
        text = path.read_text(encoding="utf-8-sig")
        return json.loads(text, object_pairs_hook=_unique_keys)
    except FileNotFoundError as exc:
        raise SongFileError(f"No existe la ficha {path}") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise SongFileError(f"No se pudo leer {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise SongFileError(
            f"{path.name} no es un JSON válido: línea {exc.lineno}, columna {exc.colno}"
        ) from exc
    except SongFileError as exc:
        raise SongFileError(f"{path.name}: {exc}") from exc
    except (RecursionError, ValueError) as exc:  # too deep, or a number with too many digits
        raise SongFileError(f"{path.name} no parece una ficha: no se pudo interpretar") from exc


def create_sheet(slug: str, folder: str | Path | None = None) -> Path:
    """Create a sheet from the template. It never overwrites an existing one."""
    if not _SLUG.fullmatch(slug):
        raise SongFileError(
            f"'{slug}' no sirve como nombre. Usa minúsculas, números y guiones, p. ej. r-u-mine"
        )
    template = resources.files("tonematch.songs").joinpath("template.json")
    path = sheet_path(slug, folder)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as file:
            file.write(template.read_text(encoding="utf-8"))
    except FileExistsError as exc:
        # mkdir raises it too, when the folder is really a file.
        if path.exists():
            raise SongFileError(f"Ya existe una ficha {slug} en {path.parent}") from exc
        raise SongFileError(f"{path.parent} no es una carpeta") from exc
    except OSError as exc:
        raise SongFileError(f"No se pudo crear {path}: {exc}") from exc
    return path


def sheet_files(folder: str | Path | None = None) -> list[Path]:
    """Return the sheets in the folder, by name. Empty if the folder does not exist."""
    return sorted(songs_dir(folder).glob("*.json"))
