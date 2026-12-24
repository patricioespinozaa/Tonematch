"""Text of the song sheets for the terminal: Markdown sheet, list and issues. In Spanish."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence

from tonematch.songs.model import Issue, Song, SongPatch, tuning_name

_LEVELS = {"error": "error", "warning": "aviso", "info": "nota"}


def _value(value: float | str) -> str:
    return value if isinstance(value, str) else f"{value:g}".replace(".", ",")


def _row(cells: Iterable[str]) -> str:
    return "| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |"


def _patch(patch: SongPatch) -> list[str]:
    title = "Patch" + (f" {patch.slot}" if patch.slot is not None else "") + f" · {patch.name}"
    if patch.role:
        title += f" ({patch.role})"
    lines = [f"## {title}", ""]
    if patch.pickup:
        lines += [f"Pastilla: {patch.pickup}", ""]
    controls = patch.amp.controls
    header = ["Ampli", "Canal", *controls]
    lines += [
        _row(header),
        _row(["---"] * len(header)),
        _row([patch.amp.model, patch.amp.channel, *map(_value, controls.values())]),
        "",
    ]
    for i, block in enumerate(patch.chain, 1):
        params = " · ".join(f"{name} {_value(v)}" for name, v in block.params.items())
        lines.append(f"{i}. **{block.block}**" + (f": {params}" if params else ""))
    if not patch.chain:
        lines.append("Sin efectos: la guitarra va directa al ampli.")
    if patch.tweaks:
        lines += ["", *(f"- Si {t.condition} → {t.action}" for t in patch.tweaks)]
    return [*lines, ""]


def one_line(text: str) -> str:
    """Return a text of a sheet that cannot start a line of its own in the output."""
    return text.replace("\n", "\\n")


def render_song(song: Song) -> str:
    """Return the sheet in Markdown: amp, chain in signal order and fine adjustments."""
    name, notes = tuning_name(song.tuning), " ".join(song.tuning)
    facts = [f"Afinación: {name}" + (f" ({notes})" if name != notes else "")]
    for i, change in enumerate(song.tempo):
        since = f" desde el compás {change.from_measure}" if i or change.from_measure > 1 else ""
        facts.append(f"{_value(change.bpm)} BPM{since}")
    lines = [f"# {song.title} · {song.artist}", "", " · ".join(facts), ""]
    for patch in song.patches:
        lines += _patch(patch)
    if song.technique:
        lines += ["## Técnica", "", *(f"- {t}" for t in song.technique), ""]
    if song.sources:
        lines += ["## Fuentes", ""]
        lines += [f"- {s.url}" + (f" ({s.note})" if s.note else "") for s in song.sources]
    return "\n".join(lines).rstrip()


def render_list(songs: Sequence[tuple[str, Song]]) -> str:
    """Return a table with one row per sheet: slug, title, artist, tuning and memories."""
    rows = [("FICHA", "TÍTULO", "ARTISTA", "AFINACIÓN", "MEMORIAS")]
    for slug, song in songs:
        slots = ", ".join(str(p.slot) for p in song.patches if p.slot is not None)
        cells = (slug, song.title, song.artist, tuning_name(song.tuning), slots or "—")
        rows.append(tuple(map(one_line, cells)))
    widths = [max(map(len, column)) for column in zip(*rows, strict=True)]
    return "\n".join(
        "  ".join(cell.ljust(w) for cell, w in zip(row, widths, strict=True)).rstrip()
        for row in rows
    )


def _count(number: int, singular: str, plural: str) -> str:
    return f"{number} {singular if number == 1 else plural}"


def render_issues(name: str, issues: Sequence[Issue], song: Song | None) -> str:
    """Return the outcome of validating a sheet, with its issues grouped by patch."""
    lines, heading = [], None
    for issue in issues:
        match = re.match(r"patches\[(\d+)\]", issue.path)
        patch = f' · patch "{song.patches[int(match[1])].id}"' if song and match else ""
        if name + patch != heading:
            heading = name + patch
            lines.append(one_line(heading))
        # The field path says where an error is. Warnings already name the block.
        text = f"{issue.path}: {issue.message}" if issue.level == "error" else issue.message
        text = " ".join(filter(None, (_LEVELS[issue.level], issue.rule, text)))
        lines.append("  " + one_line(text))
    errors = sum(i.level == "error" for i in issues)
    warnings = sum(i.level == "warning" for i in issues)
    if errors:
        verdict = f"Ficha no válida: {_count(errors, 'error', 'errores')}."
    elif warnings:
        verdict = f"Ficha válida con {_count(warnings, 'aviso', 'avisos')}."
    else:
        verdict = "Ficha válida."
    return "\n".join([*lines, one_line(f"{name}: {verdict}")])


def render_applied(name: str, saved: Sequence[str], skipped: Sequence[str]) -> str:
    """Return what was saved in a sheet and what is left to do by hand."""
    lines = [f"Guardado en {name}:" if saved else f"No cambié nada en {name}."]
    lines += [f"- {one_line(text)}" for text in saved]
    if skipped:
        lines += ["", "Sin guardar:", *(f"- {one_line(text)}" for text in skipped)]
    if saved:
        lines += ["", f"La versión anterior quedó en {name}.bak"]
    return "\n".join(lines)
