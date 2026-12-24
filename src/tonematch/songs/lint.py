"""Assembly rules for a song sheet (F0011): warnings about known mistakes, never errors.

The rules look at the role of each block, not at its name. Each rule is a pure function
that yields `(field path, message)`. Changing a rule raises `LINT_VERSION` and is noted in
the history of F0011.
"""

from __future__ import annotations

from collections.abc import Iterator

from tonematch.catalog.loader import Catalog, Effect, UnknownName
from tonematch.catalog.patch import PatchError, read_value
from tonematch.songs.model import Block, Issue, Song, SongPatch

LINT_VERSION = "1.0"

# The role is the catalog category, except for these blocks.
_ROLES = {
    "ZNR": "gate",
    "NoiseGate": "gate",
    "Aco.Sim": "simulator",
    "Octave": "pitch",
    "PitchSHFT": "pitch",
    "MonoPitch": "pitch",
    "HPS": "pitch",
    # Blocks moved by the expression pedal: what matters here is the effect they apply.
    "PDL Drive": "drive",
    "PDL Vibe": "modulation",
    "PDL PHSR": "modulation",
    "PDL FLNGR": "modulation",
    "PDL Roto": "modulation",
    "PDL Delay": "delay",
    "OSC Echo": "delay",
    "PDL Rev": "reverb",
}
GAIN = {"drive", "amp"}
AMBIENCE = {"delay", "reverb"}
DETECT = "DETCT"

Found = Iterator[tuple[str, str]]


class _Chain:
    """Blocks of a patch with their catalog effect. None if the block is unknown."""

    def __init__(self, patch: SongPatch, catalog: Catalog) -> None:
        self.patch, self.catalog = patch, catalog
        self.effects = [_effect(b, catalog) for b in patch.chain]
        self.roles = [block_role(e) if e else None for e in self.effects]

    def at(self, *roles: str) -> list[int]:
        """Return the positions of the blocks with one of the roles."""
        return [i for i, role in enumerate(self.roles) if role in roles]


def block_role(effect: Effect) -> str:
    """Return what a block does in the chain: its catalog category, with a few exceptions."""
    return _ROLES.get(effect.name, effect.category)


def _effect(block: Block, catalog: Catalog) -> Effect | None:
    try:
        return catalog.find_effect(block.block)
    except UnknownName:
        return None


def _param_id(catalog: Catalog, effect: Effect, name: str) -> str | None:
    try:
        return catalog.find_param(effect, name).id
    except UnknownName:
        return None


def _two_amps(c: _Chain) -> Found:
    if c.patch.amp.channel != "Drive":
        return
    for i in c.at("amp"):
        yield (
            "amp.channel",
            (
                f'amp.channel es "Drive" y la cadena tiene {c.patch.chain[i].block} (simulador de '
                "ampli). Dos etapas de ampli suelen sonar embarradas: pasa el ampli a Clean."
            ),
        )


def _gate_place(c: _Chain) -> Found:
    gates, gains, ambience = c.at("gate"), c.at(*GAIN), c.at(*AMBIENCE)
    # A gate before the gain is fine if another one comes after it.
    if gates and gains and gates[-1] < gains[-1]:
        yield (
            f"chain[{gates[-1]}]",
            (
                f"{c.patch.chain[gates[-1]].block} está antes de {c.patch.chain[gains[-1]].block}. "
                "El ruido nace en la ganancia: pon la puerta después."
            ),
        )
    for i in gates:
        if ambience and ambience[0] < i:
            yield (
                f"chain[{i}]",
                (
                    f"{c.patch.chain[i].block} está después de {c.patch.chain[ambience[0]].block} y "
                    "le corta la cola. Pon la puerta antes del delay y la reverb."
                ),
            )


def _two_modulations(c: _Chain) -> Found:
    found = c.at("modulation")
    if len(found) > 1:
        names = " y ".join(c.patch.chain[i].block for i in found)
        yield (
            f"chain[{found[1]}]",
            f"{names} son modulaciones. Juntas suelen tapar el riff: deja una sola.",
        )


def _gate_detect(c: _Chain) -> Found:
    gains = c.at(*GAIN)
    for i in c.at("gate"):
        effect, block = c.effects[i], c.patch.chain[i]
        if not gains or gains[0] > i or DETECT not in {p.id for p in effect.params}:
            continue
        value = next(
            (v for k, v in block.params.items() if _param_id(c.catalog, effect, k) == DETECT), None
        )
        if str(value).strip().casefold() != "gtrin":
            state = "no indica Detect" if value is None else f"tiene Detect en {value}"
            yield (
                f"chain[{i}].params",
                (
                    f"{block.block} {state} y va después de la ganancia: reacciona al ruido de la "
                    "distorsión. Usa GTRIN, que escucha la guitarra."
                ),
            )


def _too_many(c: _Chain) -> Found:
    count, limit = len(c.patch.chain), c.catalog.max_effects
    if count > limit:
        yield (
            "chain",
            (
                f"El patch tiene {count} bloques y {c.catalog.device} admite {limit}. Quita "
                f"{count - limit}."
            ),
        )


def _values(c: _Chain) -> Found:
    for i, (block, effect) in enumerate(zip(c.patch.chain, c.effects, strict=True)):
        seen = set()
        for name, value in block.params.items() if effect else ():
            try:
                param = c.catalog.find_param(effect, name)
                read_value(effect, param, value if isinstance(value, str) else f"{value:g}")
            except (UnknownName, PatchError) as exc:
                yield f"chain[{i}].params.{name}", str(exc)
                continue
            if param.id in seen:
                yield (
                    f"chain[{i}].params.{name}",
                    f"{effect.name}: {param.display} está repetido con otro nombre. Deja uno.",
                )
            seen.add(param.id)


RULES = {
    "L-01": _two_amps,
    "L-02": _gate_place,
    "L-03": _two_modulations,
    "L-04": _gate_detect,
    "L-05": _too_many,
    "L-07": _values,
}
DELAY_RULE = "L-06"  # information, not a warning


def _delay_times(song: Song, c: _Chain) -> Found:
    for i in c.at("delay"):
        for bpm in dict.fromkeys(t.bpm for t in song.tempo):
            yield (
                f"chain[{i}]",
                (
                    f"A {bpm:g} BPM, para que {c.patch.chain[i].block} siga el tempo: negra "
                    f"{60000 / bpm:.0f} ms, corchea {30000 / bpm:.0f} ms."
                ),
            )


def lint_song(song: Song, catalog: Catalog) -> list[Issue]:
    """Return the warnings and notes of every patch, without the ones it silences."""
    issues = []
    for n, patch in enumerate(song.patches):
        chain, where = _Chain(patch, catalog), f"patches[{n}]."
        ignored = patch.lint_ignore or {}
        for rule, check in RULES.items():
            if rule not in ignored:
                issues += [Issue("warning", where + p, m, rule) for p, m in check(chain)]
        for i, effect in enumerate(chain.effects):
            if effect is None:
                message = (
                    f"No conozco el bloque {patch.chain[i].block}. Puede ser de otro firmware: "
                    "revisa el nombre."
                )
                issues.append(Issue("info", f"{where}chain[{i}].block", message))
        if DELAY_RULE not in ignored:
            times = _delay_times(song, chain)
            issues += [Issue("info", where + p, m, DELAY_RULE) for p, m in times]
    return issues
