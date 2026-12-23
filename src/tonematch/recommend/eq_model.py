"""Fit of the difference curve with models of the amplifier's controls.

Each knob is modeled as a filter with a known shape (in dB, over logarithmic frequency):
Bass ≈ low shelf, Middle ≈ bell at ~650 Hz, Treble ≈ high shelf, Presence ≈ higher and
steeper shelf. The scale (dB per 10 points) comes from the calibration (1.5 dB by default).

Bounded weighted least squares finds which combination of moves best explains the
difference:

- Weights 1/σ² per band (measurement noise + disagreement between references): what is
  uncertain weighs little.
- Robust (Huber, IRLS): a band that strays far from the pattern (e.g. a note that sounded
  louder in one take) does not drag the fit.
- Forward selection: knobs are added one at a time while each one improves the fit
  significantly (Δχ² ≥ SELECT_CHI2). That way the difference is explained with the minimum
  of knobs, and Treble/Presence or Bass/Middle do not share the same effect with huge
  errors.

It also returns the standard error of each move (adaptive threshold) and the residual: what
no knob can correct.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
from scipy.optimize import lsq_linear

from tonematch.analysis.spectrum import CENTERS_HZ

CONTROLS = ("bass", "middle", "treble", "presence")
CONTROL_LABEL = {"bass": "Bass", "middle": "Middle", "treble": "Treble", "presence": "Presence"}
MAX_POINTS = 50.0
RIDGE = 0.0005  # penalizes large moves when the curve does not require them (per point²)
MODEL_ERROR_DB = 0.7  # model error: real filters are not identical to these shapes


def shape(control: str, f: np.ndarray) -> np.ndarray:
    """Response in dB of each control per dB of plateau (dimensionless)."""
    f = np.asarray(f, dtype=float)
    # Shelves with a ~1.5 octave transition and a ~2 octave bell: a midpoint between
    # passive tone stacks (wider) and digital filters (narrower).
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
    points: dict[str, float]  # estimated move in points (0-100 scale)
    stderr: dict[str, float]  # standard error of each move, in points
    fit_db: list[float]  # curve explained by the knobs
    residual_db: list[float]  # difference − fit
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
    """dB that those knob moves produce at the frequencies `f`."""
    total = np.zeros(len(np.atleast_1d(f)))
    for c, p in points.items():
        total += shape(c, f) * scales[c] * p / 10.0
    return total


def _weighted_rms(x: np.ndarray, w: np.ndarray) -> float:
    return float(np.sqrt(np.sum(w * x**2) / np.sum(w)))


HUBER_K = 2.0  # standardized residuals larger than this weigh less
SELECT_CHI2 = 5.0  # minimum χ² improvement: ≈97th percentile of the null distribution (F0009 §11)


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
    """IRLS with Huber weights. Returns (solution, final weights, robust χ²)."""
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
    fit = fit - np.average(fit, weights=wf)  # same normalization as the curve
    resid = d - fit
    return EqFit(
        points=points,
        stderr=stderr,
        fit_db=[round(float(v), 2) for v in fit],
        residual_db=[round(float(v), 2) for v in resid],
        distance_before_db=_weighted_rms(d, wf),
        distance_after_db=_weighted_rms(resid, wf),
    )
