"""From a sheet to the patch that `compare` uses, and from a report back to the sheet (F0013).

Pure: it changes a copy of the sheet's JSON and never touches files. Only parameters whose
value the sheet already has are changed. Everything else is returned as skipped, with what
the musician has to do by hand.
"""

from __future__ import annotations

import copy
from collections import Counter
from dataclasses import dataclass, field

from tonematch.catalog.loader import Catalog, Effect, UnknownName
from tonematch.catalog.patch import PatchBlock, PatchError, read_value
from tonematch.songs.model import Song, SongPatch


class ApplyError(ValueError):
    """The report does not belong to the sheet, or the request makes no sense."""


@dataclass
class Applied:
    """Result of saving changes: the new JSON of the sheet and what happened to each change."""

    data: dict
    saved: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)


def pick_patch(song: Song, patch_id: str | None) -> SongPatch:
    """Return the patch with that id. Without an id, the only one the song has."""
    ids = ", ".join(p.id for p in song.patches)
    if patch_id is None:
        if len(song.patches) > 1:
            raise ApplyError(f"{song.title} tiene varios patches. Elige uno: {ids}.")
        return song.patches[0]
    for patch in song.patches:
        if patch.id == patch_id:
            return patch
    raise ApplyError(f"{song.title} no tiene el patch '{patch_id}'. Tiene: {ids}.")


def to_patch(patch: SongPatch, catalog: Catalog) -> list[PatchBlock]:
    """Return the chain with catalog effects. Raises `PatchError` if the pedal cannot have it."""
    blocks = []
    for block in patch.chain:
        try:
            effect = catalog.find_effect(block.block)
            values = {}
            for name, value in block.params.items():
                param = catalog.find_param(effect, name)
                if param.id in values:
                    raise PatchError(f"{effect.name}: {param.display} está repetido. Deja uno.")
                text = value if isinstance(value, str) else f"{value:g}"
                values[param.id] = read_value(effect, param, text)
        except (UnknownName, PatchError) as exc:
            raise PatchError(f"Patch '{patch.id}' de la ficha: {exc}") from exc
        blocks.append(PatchBlock(effect, values))
    if len(blocks) > catalog.max_effects:
        raise PatchError(
            f"El patch '{patch.id}' de la ficha tiene {len(blocks)} bloques y {catalog.device} "
            f"admite {catalog.max_effects}."
        )
    return blocks


def _num(value: float) -> str:
    return f"{value:g}".replace("-", "−").replace(".", ",")


class _Chain:
    """Chain of a patch inside the sheet's JSON, read and changed by catalog names."""

    def __init__(self, chain: list[dict], catalog: Catalog) -> None:
        self.chain, self.catalog = chain, catalog
        self.effects = [catalog.find_effect(b["block"]) for b in chain]

    def find(self, name: str) -> int:
        return next(i for i, e in enumerate(self.effects) if e.name == name)

    def key(self, i: int, param_id: str) -> str | None:
        """Return the name the sheet uses for a parameter, or None if it does not have it."""
        effect: Effect = self.effects[i]
        names = self.chain[i]["params"]
        return next((k for k in names if self.catalog.find_param(effect, k).id == param_id), None)

    def value(self, i: int, key: str) -> float | str:
        """Return a value as the comparison reads it: "70" and 70 are the same."""
        effect, value = self.effects[i], self.chain[i]["params"][key]
        text = value if isinstance(value, str) else f"{value:g}"
        return read_value(effect, self.catalog.find_param(effect, key), text)


def _chosen(report: dict, numbers: list[int]) -> list[tuple[int, dict]]:
    suggestions = report["suggestions"]
    for number in numbers:
        if not 1 <= number <= len(suggestions):
            raise ApplyError(
                f"El informe no tiene el cambio {number}. Tiene {len(suggestions)} en total."
            )
    return [(n, suggestions[n - 1]) for n in sorted(set(numbers))]


def _check_same_chain(report: dict, chain: _Chain) -> None:
    before = [b["block"] for b in report["device"]["patch"] or []]
    if before != [e.name for e in chain.effects]:
        raise ApplyError("La cadena de la ficha cambió desde la comparación. Compara otra vez.")


def apply_changes(
    data: dict, song: Song, report: dict, numbers: list[int], catalog: Catalog
) -> Applied:
    """Return the sheet with the chosen suggestions of a report (numbered from 1).

    `data` is the JSON that `song` was read from. The report must come from comparing with
    that sheet. A parameter that changed in the sheet since then is skipped, so saving the
    same report twice does not move it twice.
    """
    source = report.get("song")
    if not source:
        raise ApplyError("El informe no se hizo desde una ficha. Compara con --song.")
    if (source["title"], source["artist"]) != (song.title, song.artist):
        raise ApplyError(f"El informe es de {source['title']}, no de {song.title}.")
    index = song.patches.index(pick_patch(song, source["patch"]))
    result = Applied(copy.deepcopy(data))
    try:
        to_patch(song.patches[index], catalog)
    except PatchError as exc:
        raise ApplyError(str(exc)) from exc
    chain = _Chain(result.data["patches"][index]["chain"], catalog)
    _check_same_chain(report, chain)
    repeated = {n for n, count in Counter(e.name for e in chain.effects).items() if count > 1}
    before = report["device"]["patch"]
    moved: dict[tuple[int, str], dict] = {}

    for number, suggestion in _chosen(report, numbers):
        device = suggestion["device"]
        known = [c for c in device["changes"] if c["from"] is not None and c["to"] is not None]
        if device["status"] != "in_patch" or not known:
            result.skipped.append(f"Cambio {number}, a mano: {device['text']}")
            continue
        if device["block"] in repeated:
            result.skipped.append(
                f"Cambio {number}, a mano: {device['block']} está más de una vez en la cadena. "
                f"{device['text']}"
            )
            continue
        i = chain.find(device["block"])
        for change in known:
            entry = moved.setdefault(
                (i, change["param"]), {"delta": 0, "range": change["range"], "numbers": []}
            )
            # The sum of the deltas, not the last target: another change may be left out.
            entry["delta"] += change["to"] - change["from"]
            entry["numbers"].append(number)

    for (i, param_id), entry in moved.items():
        key, params = chain.key(i, param_id), chain.chain[i]["params"]
        start = before[i]["params"].get(param_id)
        effect = chain.effects[i].name
        which = " y ".join(str(n) for n in entry["numbers"])
        if key is None or chain.value(i, key) != start:
            result.skipped.append(
                f"Cambio {which}: {effect} · {key or param_id} ya no vale {_num(start)} en la "
                "ficha. No lo toco: compara otra vez. Los cambios de un mismo parámetro se guardan "
                "juntos."
            )
            continue
        low, high = entry["range"]
        target = min(high, max(low, start + entry["delta"]))
        if target == start:
            result.skipped.append(f"Cambio {which}: {effect} · {key} ya está en {_num(start)}.")
            continue
        params[key] = target
        result.saved.append(f"{effect} · {key}: {_num(start)} → {_num(params[key])}")
    return result


def set_amp(data: dict, song: Song, patch_id: str | None, controls: dict[str, float]) -> Applied:
    """Return the sheet with new positions for knobs that the amp of the patch already has."""
    index = song.patches.index(pick_patch(song, patch_id))
    result = Applied(copy.deepcopy(data))
    knobs = result.data["patches"][index]["amp"]["controls"]
    for name, value in controls.items():
        key = next((k for k in knobs if k.casefold() == name.strip().casefold()), None)
        if key is None:
            raise ApplyError(
                f"El ampli de la ficha no tiene la perilla '{name}'. Tiene: {', '.join(knobs)}."
            )
        if knobs[key] == value:
            result.skipped.append(f"Ampli · {key} ya está en {_num(value)}.")
            continue
        result.saved.append(f"Ampli · {key}: {_num(knobs[key])} → {_num(value)}")
        knobs[key] = value
    return result
