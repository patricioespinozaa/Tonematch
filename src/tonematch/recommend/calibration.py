"""Calibración: cuántos dB mueve cada perilla por cada 10 puntos, en TU equipo.

Dos formas de obtenerla:
1. Barrido (`tonematch calibrate`): grabar el mismo riff con una perilla en
   varias posiciones y medir la pendiente de la curva.
2. Aprendizaje continuo: cada nueva toma tras aplicar cambios EQ es una
   observación de cuánto cambió realmente el espectro. Se combina con lo
   aprendido antes (media ponderada por número de observaciones).

Solo se guardan números (nunca audio), por defecto en ~/.tonematch/calibration.json.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from tonematch.analysis.spectrum import CENTERS_HZ, FREQ_WEIGHT
from tonematch.recommend.eq_model import CONTROLS, shape

DEFAULT_DB_PER_10 = 1.5
SCALE_BOUNDS = (0.3, 6.0)
PRIOR_WEIGHT = 1.0  # la escala por defecto vale como una observación
MIN_POINTS_TO_LEARN = 10
MIN_FIT_R2 = 0.3
DEFAULT_PATH = Path.home() / ".tonematch" / "calibration.json"


@dataclass
class Calibration:
    profile: str = "default"
    scales: dict[str, float] = field(
        default_factory=lambda: {c: DEFAULT_DB_PER_10 for c in CONTROLS}
    )
    observations: dict[str, float] = field(default_factory=lambda: {c: 0.0 for c in CONTROLS})
    history: list[dict] = field(default_factory=list)

    # ---------- persistencia ----------
    @classmethod
    def load(cls, path: str | Path | None = None, profile: str = "default") -> Calibration:
        path = Path(path) if path else DEFAULT_PATH
        if not path.is_file():
            return cls(profile=profile)
        try:
            data = json.loads(path.read_text(encoding="utf-8")).get("profiles", {}).get(profile)
        except (OSError, json.JSONDecodeError):
            return cls(profile=profile)
        if not data:
            return cls(profile=profile)
        cal = cls(profile=profile)
        cal.scales.update({c: float(v) for c, v in data.get("scales", {}).items() if c in CONTROLS})
        cal.observations.update(
            {c: float(v) for c, v in data.get("observations", {}).items() if c in CONTROLS}
        )
        cal.history = list(data.get("history", []))[-50:]
        return cal

    def save(self, path: str | Path | None = None) -> Path:
        path = Path(path) if path else DEFAULT_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        except (OSError, json.JSONDecodeError):
            data = {}
        data.setdefault("profiles", {})[self.profile] = {
            "scales": self.scales,
            "observations": self.observations,
            "history": self.history[-50:],
        }
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return path

    def summary(self) -> dict:
        return {
            "profile": self.profile,
            "scales_db_per_10": {c: round(v, 2) for c, v in self.scales.items()},
            "observations": {c: round(v, 1) for c, v in self.observations.items()},
            "calibrated": any(v > 0 for v in self.observations.values()),
        }

    # ---------- actualización ----------
    def _blend(self, control: str, estimate: float, weight: float = 1.0) -> None:
        n = self.observations[control]
        est = float(np.clip(estimate, *SCALE_BOUNDS))
        prior_n = n + PRIOR_WEIGHT
        self.scales[control] = (prior_n * self.scales[control] + weight * est) / (prior_n + weight)
        self.observations[control] = n + weight

    def learn_from_takes(
        self, previous_curve: list[float], new_curve: list[float], applied_points: dict[str, float]
    ) -> dict[str, float]:
        """Actualiza con el cambio observado entre dos tomas tras mover perillas EQ.

        `applied_points`: puntos movidos con signo (p. ej. {"middle": 30}).
        Devuelve las escalas estimadas en esta observación (vacío si no fue fiable).
        """
        moved = {
            c: float(p)
            for c, p in applied_points.items()
            if c in CONTROLS and abs(p) >= MIN_POINTS_TO_LEARN
        }
        if not moved:
            return {}
        delta = np.asarray(new_curve, dtype=float) - np.asarray(previous_curve, dtype=float)
        w = FREQ_WEIGHT
        cols = [shape(c, CENTERS_HZ) * p / 10.0 for c, p in moved.items()]
        A = np.column_stack(cols + [np.ones(len(delta))])
        sw = np.sqrt(w)
        sol, *_ = np.linalg.lstsq(A * sw[:, None], delta * sw, rcond=None)
        pred = A @ sol
        ss_res = np.sum(w * (delta - pred) ** 2)
        ss_tot = np.sum(w * (delta - np.average(delta, weights=w)) ** 2)
        r2 = 1 - ss_res / ss_tot if ss_tot > 0 else 0.0
        if r2 < MIN_FIT_R2:
            self.history.append(
                {"type": "takes", "moved": moved, "r2": round(float(r2), 2), "used": False}
            )
            return {}
        estimates = {c: float(sol[i]) for i, c in enumerate(moved)}
        for c, est in estimates.items():
            if est > 0:  # una escala negativa significa que la observación no es fiable
                self._blend(c, est)
        self.history.append(
            {
                "type": "takes",
                "moved": moved,
                "r2": round(float(r2), 2),
                "estimates": {c: round(v, 2) for c, v in estimates.items()},
                "used": True,
            }
        )
        return estimates

    def calibrate_sweep(self, control: str, curves_by_position: dict[float, list[float]]) -> float:
        """Barrido de una perilla: {posición (0-100): curva normalizada}. Devuelve dB por 10 puntos."""
        if control not in CONTROLS:
            raise ValueError(f"Control desconocido: {control}. Usa uno de {', '.join(CONTROLS)}.")
        if len(curves_by_position) < 2:
            raise ValueError("Se necesitan al menos dos posiciones de la perilla.")
        pos = np.array(sorted(curves_by_position))
        curves = np.array([curves_by_position[p] for p in pos])
        # Pendiente por banda (dB por punto) y proyección sobre la forma del control.
        x = pos - pos.mean()
        slope = (x[:, None] * (curves - curves.mean(axis=0))).sum(axis=0) / (x**2).sum()
        sh = shape(control, CENTERS_HZ)
        sh_c = sh - np.average(sh, weights=FREQ_WEIGHT)
        sl_c = slope - np.average(slope, weights=FREQ_WEIGHT)
        db_per_point = float(np.sum(FREQ_WEIGHT * sh_c * sl_c) / np.sum(FREQ_WEIGHT * sh_c**2))
        estimate = db_per_point * 10
        self._blend(control, estimate, weight=float(len(pos) - 1))
        self.history.append(
            {
                "type": "sweep",
                "control": control,
                "positions": [float(p) for p in pos],
                "estimate": round(estimate, 2),
            }
        )
        return estimate
