"""Ajuste de la curva de diferencias con modelos de los controles del amplificador.

Cada perilla se modela como un filtro con forma conocida (en dB, sobre
frecuencia logarítmica): Bass ≈ shelf grave, Middle ≈ campana en ~650 Hz,
Treble ≈ shelf agudo, Presence ≈ shelf más alto y empinado. La escala
(dB por cada 10 puntos) viene de la calibración (por defecto 1,5 dB).

Se resuelve por mínimos cuadrados ponderados con límites cuál combinación de
movimientos explica mejor la diferencia:

- Pesos 1/σ² por banda (ruido de medida + desacuerdo entre referencias): lo
  incierto pesa poco.
- Robusto (Huber, IRLS): una banda que se aparta mucho del patrón (p. ej. una
  nota que en una toma sonó más fuerte) no arrastra el ajuste.
- Selección hacia adelante: se agregan perillas de a una mientras cada una
  mejore el ajuste de forma significativa (Δχ² ≥ SELECT_CHI2). Así la
  diferencia se explica con el mínimo de perillas y Treble/Presence o
  Bass/Middle no se reparten el mismo efecto con errores enormes.

Se devuelve también el error típico de cada movimiento (umbral adaptativo) y el
residuo: lo que ninguna perilla puede corregir.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy.optimize import lsq_linear

from tonematch.analysis.spectrum import CENTERS_HZ

CONTROLS = ("bass", "middle", "treble", "presence")
CONTROL_LABEL = {"bass": "Bass", "middle": "Middle", "treble": "Treble", "presence": "Presence"}
MAX_POINTS = 50.0
RIDGE = 0.0005  # penaliza movimientos grandes cuando la curva no los exige (por punto²)
MODEL_ERROR_DB = 0.7  # error de modelo: los filtros reales no son idénticos a estas formas


def shape(control: str, f: np.ndarray) -> np.ndarray:
    """Respuesta en dB de cada control por cada dB de plateau (adimensional)."""
    f = np.asarray(f, dtype=float)
    # Shelves de transición ~1,5 octavas y campana de ~2 octavas: un punto medio entre
    # los tone stacks pasivos (más anchos) y los filtros digitales (más estrechos).
    if control == "bass":
        return 1.0 / (1.0 + (f / 150.0) ** 3)
    if control == "middle":
        return np.exp(-0.5 * (np.log2(f / 650.0) / 1.0) ** 2)
    if control == "treble":
        return 1.0 / (1.0 + (2500.0 / f) ** 3)
    if control == "presence":
        return 1.0 / (1.0 + (5000.0 / f) ** 3)
    raise ValueError(control)


@dataclass(frozen=True)
class EqFit:
    points: dict[str, float]  # movimiento estimado en puntos (escala 0-100)
    stderr: dict[str, float]  # error típico de cada movimiento, en puntos
    fit_db: list[float]  # curva que explican las perillas
    residual_db: list[float]  # diferencia − ajuste
    distance_before_db: float
    distance_after_db: float

    @property
    def explained_pct(self) -> float:
        if self.distance_before_db <= 1e-9:
            return 0.0
        return float(
            np.clip(100 * (1 - (self.distance_after_db / self.distance_before_db) ** 2), 0, 100)
        )

    def to_dict(self) -> dict:
        d = asdict(self)
        d["explained_pct"] = round(self.explained_pct, 1)
        return d


def response_db(points: dict[str, float], scales: dict[str, float], f: np.ndarray) -> np.ndarray:
    """dB que producen esos movimientos de perilla en las frecuencias `f`."""
    total = np.zeros(len(np.atleast_1d(f)))
    for c, p in points.items():
        total += shape(c, f) * scales[c] * p / 10.0
    return total


def _weighted_rms(x: np.ndarray, w: np.ndarray) -> float:
    return float(np.sqrt(np.sum(w * x**2) / np.sum(w)))


HUBER_K = 2.0  # residuos estandarizados mayores que esto pesan menos
SELECT_CHI2 = 5.0  # mejora mínima de χ²: percentil ≈97 de la distribución nula (F0009 §11)


def _solve(A: np.ndarray, d: np.ndarray, w: np.ndarray, n_knobs: int) -> np.ndarray:
    sw = np.sqrt(w)
    ridge = np.hstack([np.sqrt(RIDGE) * np.eye(n_knobs), np.zeros((n_knobs, 1))])
    A_aug = np.vstack([A * sw[:, None], ridge])
    d_aug = np.concatenate([d * sw, np.zeros(n_knobs)])
    lb = [-MAX_POINTS] * n_knobs + [-np.inf]
    ub = [MAX_POINTS] * n_knobs + [np.inf]
    return lsq_linear(A_aug, d_aug, bounds=(lb, ub)).x


def _robust_fit(
    A: np.ndarray, d: np.ndarray, base_w: np.ndarray, sigma: np.ndarray, n_knobs: int
) -> tuple[np.ndarray, np.ndarray, float]:
    """IRLS con pesos de Huber. Devuelve (solución, pesos finales, χ² robusto)."""
    w = base_w.copy()
    for _ in range(8):
        sol = _solve(A, d, w, n_knobs)
        z = np.abs(d - A @ sol) / sigma
        huber = np.where(z <= HUBER_K, 1.0, HUBER_K / np.maximum(z, 1e-12))
        w = base_w * huber
    sol = _solve(A, d, w, n_knobs)
    chi2 = float(np.sum(w * (d - A @ sol) ** 2))
    return sol, w, chi2


def fit_eq(
    diff_db: list[float],
    sigma_db: list[float],
    weight: list[float],
    scales: dict[str, float],
    sigma_factor: float = 1.0,
) -> EqFit:
    d = np.asarray(diff_db, dtype=float)
    wf = np.asarray(weight, dtype=float)
    sigma = sigma_factor * np.sqrt(np.asarray(sigma_db, dtype=float) ** 2 + MODEL_ERROR_DB**2)
    base_w = wf / sigma**2
    cols = {c: shape(c, CENTERS_HZ) * scales[c] / 10.0 for c in CONTROLS}
    ones = np.ones(len(d))

    def design(sel: list[str]) -> np.ndarray:
        return np.column_stack([cols[c] for c in sel] + [ones])

    selected: list[str] = []
    _, _, chi2 = _robust_fit(design([]), d, base_w, sigma, 0)
    while len(selected) < len(CONTROLS):
        best = None
        for c in CONTROLS:
            if c in selected:
                continue
            _, _, chi2_c = _robust_fit(design(selected + [c]), d, base_w, sigma, len(selected) + 1)
            if best is None or chi2_c < best[1]:
                best = (c, chi2_c)
        if best is None or chi2 - best[1] < SELECT_CHI2:
            break
        selected.append(best[0])
        chi2 = best[1]

    A = design(selected)
    sol, w_final, _ = _robust_fit(A, d, base_w, sigma, len(selected))
    cov = np.linalg.pinv((A * w_final[:, None]).T @ A + np.diag([RIDGE] * len(selected) + [0.0]))
    se_sel = np.sqrt(np.maximum(np.diag(cov)[: len(selected)], 0))
    points = {c: 0.0 for c in CONTROLS}
    stderr = {c: float("inf") for c in CONTROLS}
    for i, c in enumerate(selected):
        points[c], stderr[c] = float(sol[i]), float(se_sel[i])

    fit = A[:, : len(selected)] @ sol[: len(selected)] if selected else np.zeros(len(d))
    fit = fit - np.average(fit, weights=wf)  # misma normalización que la curva
    resid = d - fit
    return EqFit(
        points=points,
        stderr=stderr,
        fit_db=[round(float(v), 2) for v in fit],
        residual_db=[round(float(v), 2) for v in resid],
        distance_before_db=_weighted_rms(d, wf),
        distance_after_db=_weighted_rms(resid, wf),
    )
