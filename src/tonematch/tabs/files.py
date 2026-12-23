"""Read a practice tab from disk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


class TabReadError(Exception):
    """The file cannot be opened or is not JSON. The message is for the user."""


def _reject_constant(name: str) -> None:
    raise ValueError(f"{name} is not JSON")  # Python accepts NaN; the browser does not


def read_tab(path: str | Path) -> Any:
    """Return the content of a tab file, not validated yet."""
    path = Path(path)
    try:
        # utf-8-sig: the Windows Notepad can add a byte order mark.
        text = path.read_text(encoding="utf-8-sig")
        return json.loads(text, parse_constant=_reject_constant)
    except FileNotFoundError as exc:
        raise TabReadError(f"No se pudo abrir {path.name}: no existe.") from exc
    except OSError as exc:
        raise TabReadError(
            f"No se pudo abrir {path.name}: no es un archivo que se pueda leer."
        ) from exc
    except (ValueError, RecursionError) as exc:
        raise TabReadError(f"No se pudo leer {path.name}: no es un JSON válido.") from exc
