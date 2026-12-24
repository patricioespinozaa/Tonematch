"""Files of the song sheets: folder, names, reading and writing. It does not validate them."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
import unicodedata
from importlib import resources
from pathlib import Path
from typing import Any

DEFAULT_DIR = Path.home() / ".tonematch" / "songs"
DIR_VARIABLE = "TONEMATCH_SONGS_DIR"
LINE_WIDTH = 96
MAX_SLUG = 60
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


def slug_for(title: str) -> str:
    """Return the file name for a song, e.g. `r-u-mine`. Empty if no Latin letter is left."""
    plain = unicodedata.normalize("NFKD", title.replace("'", "")).encode("ascii", "ignore")
    words = re.findall(r"[a-z0-9]+", plain.decode().lower())
    return "-".join(words)[:MAX_SLUG].strip("-")


def text_version(text: str) -> str:
    """Return a digest of the text of a sheet, to notice that the file changed."""
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()[:16]


def read_text(path: Path) -> str:
    """Return the text of a sheet as it is in the file, valid or not."""
    try:
        return path.read_text(encoding="utf-8-sig")
    except FileNotFoundError as exc:
        raise SongFileError(f"No existe la ficha {path}") from exc
    except (OSError, UnicodeDecodeError) as exc:
        raise SongFileError(f"No se pudo leer {path}: {exc}") from exc


def read_sheet(path: Path) -> Any:
    """Return the JSON of a sheet, without checking its shape."""
    return parse_sheet(read_text(path), path.name)


def parse_sheet(text: str, name: str) -> Any:
    """Return the JSON written in `text`, without checking its shape. `name` is for the errors."""
    try:
        data = json.loads(text, object_pairs_hook=_unique_keys)
        json.dumps(data, ensure_ascii=False).encode()  # half an emoji (\ud83c) cannot be saved
        return data
    except json.JSONDecodeError as exc:
        raise SongFileError(
            f"{name} no es un JSON válido: línea {exc.lineno}, columna {exc.colno}"
        ) from exc
    except SongFileError as exc:
        raise SongFileError(f"{name}: {exc}") from exc
    except (RecursionError, ValueError) as exc:  # too deep, too many digits or broken text
        raise SongFileError(f"{name} no parece una ficha: no se pudo interpretar") from exc


def create_sheet(
    slug: str, folder: str | Path | None = None, fields: dict[str, str] | None = None
) -> Path:
    """Create a sheet from the template. It never overwrites an existing one.

    `fields` replaces values of the template, such as the title.
    """
    if not _SLUG.fullmatch(slug):
        raise SongFileError(
            f"'{slug}' no sirve como nombre. Usa minúsculas, números y guiones, p. ej. r-u-mine"
        )
    template = resources.files("tonematch.songs").joinpath("template.json")
    text = template.read_text(encoding="utf-8")
    if fields:
        text = format_sheet(json.loads(text) | fields) + "\n"
    try:
        content = text.encode()
    except UnicodeEncodeError as exc:  # half an emoji
        raise SongFileError(
            "El título o el artista tiene un carácter que no se puede guardar"
        ) from exc
    path = sheet_path(slug, folder)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        file = path.open("xb")
        try:
            with file:
                file.write(content)
        except OSError:
            path.unlink()  # half a sheet would block the name
            raise
    except FileExistsError as exc:
        # mkdir raises it too, when the folder is really a file.
        if path.exists():
            raise SongFileError(f"Ya existe una ficha {slug} en {path.parent}") from exc
        raise SongFileError(f"{path.parent} no es una carpeta") from exc
    except OSError as exc:
        raise SongFileError(f"No se pudo crear {path}: {exc}") from exc
    return path


def format_sheet(data: Any, indent: int = 0) -> str:
    """Return JSON that is easy to edit by hand: what fits in one line stays in one line."""
    line = json.dumps(data, ensure_ascii=False)
    if not isinstance(data, (dict, list)) or not data:
        return line
    if indent and len(line) + indent <= LINE_WIDTH:
        return line
    pad, end = " " * (indent + 2), " " * indent
    if isinstance(data, dict):
        rows = [
            f"{pad}{json.dumps(k, ensure_ascii=False)}: {format_sheet(v, indent + 2)}"
            for k, v in data.items()
        ]
        return "{\n" + ",\n".join(rows) + f"\n{end}}}"
    rows = [pad + format_sheet(v, indent + 2) for v in data]
    return "[\n" + ",\n".join(rows) + f"\n{end}]"


def save_sheet(path: Path, data: Any) -> Path:
    """Replace a sheet and return its backup, `<name>.json.bak`, with the previous content."""
    path = path.resolve()  # a link keeps pointing to the sheet
    backup = path.with_name(path.name + ".bak")
    temporary = None
    try:
        backup.write_bytes(path.read_bytes())
        # Written next to it and then moved, so an interruption never leaves half a sheet.
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=path.parent, suffix=".tmp", delete=False
        ) as file:
            temporary = Path(file.name)
            file.write(format_sheet(data) + "\n")
        shutil.copymode(path, temporary)
        temporary.replace(path)
    except OSError as exc:
        raise SongFileError(f"No se pudo guardar {path}: {exc}") from exc
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)
    return backup


def sheet_files(folder: str | Path | None = None) -> list[Path]:
    """Return the sheets in the folder, by name. Empty if the folder does not exist."""
    return sorted(songs_dir(folder).glob("*.json"))
