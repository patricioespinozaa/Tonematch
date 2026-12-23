"""Calibration: how many dB each knob moves per 10 points, on YOUR gear.

Two ways to get it:
1. Sweep (`tonematch calibrate`): record the same riff with one knob in several positions
   and measure the slope of the curve.
2. Continuous learning: each new take after applying EQ changes is an observation of how
   much the spectrum really changed. It is combined with what was learned before (mean
   weighted by number of observations).

Only numbers are stored (never audio), by default in ~/.tonematch/calibration.json.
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
PRIOR_WEIGHT = 1.0  # the default scale counts as one observation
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

    # ---------- persistence ----------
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

    # ---------- update ----------
    def _blend(self, control: str, estimate: float, weight: float = 1.0) -> None:
        n = self.observations[control]
        est = float(np.clip(estimate, *SCALE_BOUNDS))
        prior_n = n + PRIOR_WEIGHT
        self.scales[control] = (prior_n * self.scales[control] + weight * est) / (prior_n + weight)
        self.observations[control] = n + weight

    def learn_from_takes(
        self, previous_curve: list[float], new_curve: list[float], applied_points: dict[str, float]
    ) -> dict[str, float]:
        """Update with the change observed between two takes after moving EQ knobs.

        `applied_points`: signed points moved (e.g. {"middle": 30}).
        Returns the scales estimated in this observation (empty if it was not reliable).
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
            if est > 0:  # a negative scale means that the observation is not reliable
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
        """Sweep of one knob: {position (0-100): normalized curve}. Returns dB per 10 points."""
        if control not in CONTROLS:
            raise ValueError(f"Control desconocido: {control}. Usa uno de {', '.join(CONTROLS)}.")
        if len(curves_by_position) < 2:
            raise ValueError("Se necesitan al menos dos posiciones de la perilla.")
        pos = np.array(sorted(curves_by_position))
        curves = np.array([curves_by_position[p] for p in pos])
        # Slope per band (dB per point) and projection onto the control's shape.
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
