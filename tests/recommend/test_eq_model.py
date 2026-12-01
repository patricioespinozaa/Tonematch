import numpy as np
import pytest

from tonematch.analysis.spectrum import CENTERS_HZ, FREQ_WEIGHT
from tonematch.recommend.eq_model import CONTROLS, fit_eq, response_db

SCALES = {c: 1.5 for c in CONTROLS}
SIGMA = [0.8] * len(CENTERS_HZ)
WEIGHT = list(FREQ_WEIGHT)


def _curve(points: dict[str, float], noise: float = 0.0, seed: int = 0) -> list[float]:
    d = response_db(points, SCALES, CENTERS_HZ)
    d = d - np.average(d, weights=FREQ_WEIGHT)
    return list(d + np.random.default_rng(seed).normal(0, noise, len(d)))


@pytest.mark.parametrize(
    "control,points", [("bass", -30), ("middle", 30), ("treble", 40), ("presence", -30)]
)
def test_recovers_single_knob(control, points):
    fit = fit_eq(_curve({control: points}), SIGMA, WEIGHT, SCALES)
    assert fit.points[control] == pytest.approx(points, abs=4)
    others = [c for c in CONTROLS if c != control]
    assert all(abs(fit.points[c]) < 5 for c in others)
    assert fit.explained_pct > 95


def test_recovers_two_knobs_with_noise():
    fit = fit_eq(_curve({"bass": 30, "treble": -30}, noise=0.5), SIGMA, WEIGHT, SCALES)
    assert fit.points["bass"] == pytest.approx(30, abs=10)
    assert fit.points["treble"] == pytest.approx(-30, abs=10)


def test_noise_alone_selects_no_knob():
    for seed in range(10):
        fit = fit_eq(_curve({}, noise=0.8, seed=seed), SIGMA, WEIGHT, SCALES)
        assert (
            sum(abs(v) > 0 for v in fit.points.values()) <= 1
        )  # ≈ 2σ: a lo sumo un falso positivo raro


def test_single_outlier_band_does_not_drive_the_fit():
    d = _curve({})
    d[4] = 6.0  # una banda aislada (p. ej. una nota más fuerte en una toma)
    fit = fit_eq(d, SIGMA, WEIGHT, SCALES)
    assert all(abs(v) < 10 for v in fit.points.values())
    assert max(np.abs(fit.residual_db)) > 4  # queda en el residuo, para el EQ gráfico


def test_scale_changes_points_not_shape():
    big = {c: 3.0 for c in CONTROLS}
    fit = fit_eq(_curve({"middle": 30}), SIGMA, WEIGHT, big)
    assert fit.points["middle"] == pytest.approx(
        15, abs=3
    )  # misma curva, perilla el doble de efectiva
