"""De sugerencias genéricas a parámetros reales del pedal (F0002).

Puro: recibe el catálogo ya cargado y el patch ya leído. No cambia qué se
sugiere (eso es de `engine.py`), solo dónde se hace.

Los puntos genéricos (0-100) son un porcentaje del recorrido del parámetro.
Donde Zoom no publica la equivalencia (segundos de Decay, Hz de Rate) no se
inventa un valor: se da un paso de prueba o se deja al oído.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from math import log2

from tonematch.catalog.loader import Catalog, Effect, Param
from tonematch.catalog.patch import PatchBlock
from tonematch.recommend.engine import Suggestion
from tonematch.recommend.eq_model import CONTROLS

TRIAL_STEP = 0.2  # parte del recorrido, cuando no hay equivalencia publicada
LONG_REVERB_S = 1.5  # desde aquí se propone una reverb de sala grande
# Banda del EQ gráfico que mejor reemplaza a cada perilla (centro de su zona, F0009).
EQ_BAND_HZ = {"bass": 100.0, "middle": 800.0, "treble": 3200.0, "presence": 6400.0}
PEDAL_NAME = {  # nombre más común del parámetro en los amplis del pedal
    "gain": "Gain",
    "bass": "Bass",
    "middle": "MID",
    "treble": "Treble",
    "presence": "PRSNC",
}

IN_PATCH = "in_patch"  # el patch tiene el parámetro
TO_ADD = "to_add"  # hay que agregar un bloque
NOT_IN_PATCH = "not_in_patch"  # el patch no lo tiene: ampli real u otra vía
NO_PATCH = "no_patch"  # no se indicó el patch


@dataclass(frozen=True)
class Change:
    param: str
    label: str
    to: float | None  # None: no se conoce el valor de partida
    delta: float | None
    range: tuple[float, float]
    unit: str | None = None
    start: float | None = None
    clipped: bool = False

    def to_dict(self) -> dict:
        d = asdict(self)
        d["from"] = d.pop("start")
        return d

    def text(self) -> str:
        unit = f" {self.unit}" if self.unit else ""
        if self.start is not None and self.start == self.to:
            return f"{self.label} ya está en {_num(self.to)}{unit}, su tope"
        if self.start is not None:
            out = f"{self.label}: {_num(self.start)} → {_num(self.to)}{unit}"
        elif self.delta is not None:
            out = f"{self.label}: {_num(self.delta, signed=True)}{unit}"
        else:
            out = f"{self.label}: {_num(self.to)}{unit}"
        return out + (" (llega al tope)" if self.clipped else "")


@dataclass(frozen=True)
class DeviceTarget:
    status: str
    text: str
    block: str | None = None
    changes: list[Change] = field(default_factory=list)
    # Puntos genéricos realmente movidos, para aprender la calibración. None: no equivale.
    learn_points: float | None = None

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "block": self.block,
            "changes": [c.to_dict() for c in self.changes],
            "text": self.text,
            "learn_points": self.learn_points,
        }


def _num(x: float, signed: bool = False) -> str:
    sign = "−" if x < 0 else ("+" if signed else "")
    return sign + f"{abs(x):g}".replace(".", ",")


def _move(param: Param, current: object, delta: float) -> Change:
    """Mueve un parámetro sin salir de su rango. `current` desconocido o no numérico: solo delta."""
    delta = round(delta) or (1 if delta > 0 else -1)
    lo, hi = param.range
    common = {"param": param.id, "label": param.display, "range": param.range, "unit": param.unit}
    if not isinstance(current, (int, float)):
        return Change(to=None, delta=delta, **common)
    to = min(hi, max(lo, current + delta))
    return Change(to=to, delta=to - current, start=current, clipped=to != current + delta, **common)


class _Mapper:
    """Aplica las sugerencias en orden sobre una copia del patch."""

    def __init__(self, catalog: Catalog, patch: list[PatchBlock] | None, scales: dict[str, float]):
        self.catalog = catalog
        self.known = patch is not None
        self.blocks = [(b.effect, dict(b.values)) for b in patch or []]
        self.added: set[int] = set()
        self.scales = scales

    # ---------- utilidades ----------
    def _with(self, control: str) -> list[tuple[Effect, dict]]:
        return [b for b in self.blocks if control in b[0].controls]

    def _commit(self, values: dict, change: Change) -> None:
        if change.to is not None:
            values[change.param] = change.to

    def _add(self, need: str, options: str) -> tuple[Effect, dict, str]:
        """Bloque propuesto para agregar y cómo decirlo."""
        effect = self.catalog.effects[self.catalog.suggested[need]]
        full = self.known and len(self.blocks) >= self.catalog.max_effects
        values: dict = {}
        if self.known:
            lead = f"Agrega {effect.name}"
            if full:
                lead += f" (tu patch ya usa los {self.catalog.max_effects} bloques: reemplaza uno)"
        else:
            lead = f"{effect.name} (o {options} que ya uses)"
        self.blocks.append((effect, values))
        self.added.add(id(values))
        return effect, values, lead

    def _status(self, values: dict) -> str:
        if id(values) not in self.added:
            return IN_PATCH
        return TO_ADD if self.known else NO_PATCH

    # ---------- perillas ----------
    def knob(self, s: Suggestion) -> DeviceTarget:
        control = s.control_id
        points = s.knob_delta if s.action == "subir" else -s.knob_delta
        if not self.known:
            where = (
                "de tu bloque de ampli o drive" if control == "gain" else "de tu bloque de ampli"
            )
            return DeviceTarget(
                NO_PATCH,
                f"{PEDAL_NAME[control]} {where}: {_num(points, signed=True)} % del recorrido",
                learn_points=points,
            )
        blocks = self._with(control)
        if blocks:
            # Ampli antes que drive; entre drives, el último, que es el que define la distorsión.
            effect, values = next((b for b in blocks if b[0].category == "amp"), blocks[-1])
            mapped = effect.controls[control]
            param = effect.param(mapped.param)
            sign = -1 if mapped.invert else 1
            change = _move(param, values.get(param.id), sign * points / 100 * param.span)
            self._commit(values, change)
            learn = None if mapped.invert else round(change.delta / param.span * 100, 1)
            note = " (este control va al revés)" if mapped.invert else ""
            return DeviceTarget(
                IN_PATCH, f"{effect.name} · {change.text()}{note}", effect.name, [change], learn
            )
        if control == "gain":
            text = "Tu patch no tiene un bloque con ganancia: muévela en tu amplificador"
            text += " o agrega un drive." if points > 0 else "."
            return DeviceTarget(NOT_IN_PATCH, text, learn_points=points)
        db = points / 10 * self.scales[control]
        band = self._band(EQ_BAND_HZ[control], db)
        if band:
            return band
        eq = self.catalog.effects[self.catalog.suggested["graphic_eq"]]
        param = self._nearest(eq, EQ_BAND_HZ[control])
        return DeviceTarget(
            NOT_IN_PATCH,
            f"Tu patch no tiene {s.control}: muévelo en tu amplificador, o agrega {eq.name} con "
            f"{param.display} en {_num(self._db(param, db), signed=True)} dB.",
            learn_points=points,
        )

    # ---------- ecualizador ----------
    @staticmethod
    def _nearest(effect: Effect, hz: float) -> Param:
        band = min(effect.eq_bands_hz, key=lambda b: abs(log2(effect.eq_bands_hz[b] / hz)))
        return effect.param(band)

    @staticmethod
    def _db(param: Param, db: float) -> int:
        lo, hi = param.range
        return int(min(hi, max(lo, round(db))))

    def _band(self, hz: float, db: float) -> DeviceTarget | None:
        """Ajusta la banda más cercana de un EQ gráfico que ya esté en el patch."""
        eqs = [b for b in self.blocks if b[0].eq_bands_hz]
        if not eqs:
            return None
        effect, values = eqs[0]
        return self._set_band(effect, values, hz, db, effect.name)

    def _set_band(
        self, effect: Effect, values: dict, hz: float, db: float, lead: str
    ) -> DeviceTarget:
        param = self._nearest(effect, hz)
        is_new = id(values) in self.added
        change = _move(param, values.get(param.id, 0 if is_new else None), db)
        self._commit(values, change)
        return DeviceTarget(
            self._status(values), f"{lead} · {change.text()}", effect.name, [change]
        )

    def graphic_eq(self, s: Suggestion) -> DeviceTarget:
        found = self._band(s.value_num, s.value_db)
        if found:
            return found
        effect, values, lead = self._add("graphic_eq", "el EQ gráfico")
        return self._set_band(effect, values, s.value_num, s.value_db, lead)

    # ---------- efectos ----------
    def _trial(self, control_keys: tuple[str, ...], up: bool) -> DeviceTarget | None:
        """Paso de prueba en el primer parámetro que todavía tenga recorrido."""
        blocks = [b for b in self.blocks if any(k in b[0].controls for k in control_keys)]
        if not blocks:
            return None
        effect, values = blocks[-1]
        params = [
            effect.param(effect.controls[k].param) for k in control_keys if k in effect.controls
        ]
        for param in params:
            step = TRIAL_STEP * param.span * (1 if up else -1)
            change = _move(param, values.get(param.id), step)
            if change.delta:
                self._commit(values, change)
                return DeviceTarget(
                    self._status(values),
                    f"{effect.name} · {change.text()} (paso de prueba, ajusta de oído)",
                    effect.name,
                    [change],
                )
        names = " y ".join(p.display for p in params)
        return DeviceTarget(
            IN_PATCH, f"{effect.name}: {names} ya está en el tope. Prueba otro bloque.", effect.name
        )

    def compressor(self, s: Suggestion) -> DeviceTarget:
        up = s.action == "subir"
        found = self._trial(("compressor",), up)
        if found:
            return found
        if not up:
            text = (
                "Tu patch no tiene compresor: revisa el del amplificador u otro pedal."
                if self.known
                else "Baja la compresión del bloque que uses (Sense en Comp, SUSTN en GrayComp)."
            )
            return DeviceTarget(NOT_IN_PATCH if self.known else NO_PATCH, text)
        effect, values, lead = self._add("compressor", "el compresor")
        param = effect.param(effect.controls["compressor"].param)
        return DeviceTarget(
            self._status(values), f"{lead} · sube {param.display} de a poco, de oído", effect.name
        )

    def reverb(self, s: Suggestion) -> DeviceTarget:
        up = s.action == "subir"
        found = self._trial(("reverb_decay", "reverb_mix"), up)
        if found:
            return found
        if not up:
            text = (
                "Tu patch no tiene reverb: bájala en tu amplificador."
                if self.known
                else "Baja Decay o Mix de tu bloque de reverb."
            )
            return DeviceTarget(NOT_IN_PATCH if self.known else NO_PATCH, text)
        need = "reverb_long" if s.value_num >= LONG_REVERB_S else "reverb_short"
        effect, values, lead = self._add(need, "la reverb")
        return DeviceTarget(
            self._status(values),
            f"{lead} · Decay y Mix de oído, hasta que la cola dure ≈ {_num(round(s.value_num, 1))} s",
            effect.name,
        )

    def delay(self, s: Suggestion) -> DeviceTarget:
        ms = round(s.value_num)

        def fits(effect: Effect) -> bool:
            lo, hi = effect.param(effect.controls["delay_time"].param).range
            return lo <= ms <= hi

        blocks = self._with("delay_time")
        usable = [b for b in blocks if fits(b[0])]
        prefix = ""
        if usable:
            effect, values = usable[-1]
            lead = effect.name
        else:
            if blocks:
                prefix = f"{blocks[-1][0].name} no llega a {ms} ms. "
            effect, values, lead = self._add("delay", "el delay")
        param = effect.param(effect.controls["delay_time"].param)
        start = values.get(param.id)
        start = start if isinstance(start, (int, float)) else None
        change = Change(
            param.id,
            param.display,
            ms,
            None if start is None else ms - start,
            param.range,
            param.unit,
            start,
        )
        self._commit(values, change)
        return DeviceTarget(
            self._status(values),
            f"{prefix}{lead} · {change.text()}, con F.B. y Mix de oído",
            effect.name,
            [change],
        )

    def modulation(self, s: Suggestion) -> DeviceTarget:
        kind = "tremolo" if s.control == "Trémolo" else "chorus"
        blocks = self._with(f"{kind}_rate")
        if blocks:
            effect, values = blocks[-1]
            lead = effect.name
        else:
            effect, values, lead = self._add(
                kind, "el trémolo" if kind == "tremolo" else "el chorus"
            )
        rate = effect.param(effect.controls[f"{kind}_rate"].param)
        depth = effect.param(effect.controls[f"{kind}_depth"].param)
        return DeviceTarget(
            self._status(values),
            f"{lead} · {rate.display} de oído hasta ≈ {_num(round(s.value_num, 2))} oscilaciones "
            f"por segundo, y {depth.display} según la intensidad",
            effect.name,
        )


def map_to_device(
    suggestions: list[Suggestion],
    catalog: Catalog,
    patch: list[PatchBlock] | None,
    scales: dict[str, float],
) -> list[DeviceTarget]:
    """Un destino por sugerencia, en el mismo orden. `patch=None`: no se conoce el patch."""
    mapper = _Mapper(catalog, patch, scales)
    out = []
    for s in suggestions:
        if s.control_id == "gain" or s.control_id in CONTROLS:
            out.append(mapper.knob(s))
        elif s.control_id == "graphic_eq":
            out.append(mapper.graphic_eq(s))
        else:
            out.append(getattr(mapper, s.control_id)(s))
    return out
