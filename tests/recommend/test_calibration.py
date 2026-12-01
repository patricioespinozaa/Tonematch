import numpy as np
import pytest

from tonematch.analysis.spectrum import CENTERS_HZ, FREQ_WEIGHT
from tonematch.recommend.calibration import DEFAULT_DB_PER_10, Calibration
from tonematch.recommend.eq_model import response_db

TRUE_SCALES = {"bass": 2.5, "middle": 2.5, "treble": 2.5, "presence": 2.5}


def _curve(points: dict[str, float]) -> list[float]:
    d = response_db(points, TRUE_SCALES, CENTERS_HZ)
    return list(d - np.average(d, weights=FREQ_WEIGHT))


def test_sweep_measures_scale_and_blends_with_prior():
    cal = Calibration()
    est = cal.calibrate_sweep(
        "middle", {30: _curve({"middle": -20}), 50: _curve({}), 70: _curve({"middle": 20})}
    )
    assert est == pytest.approx(2.5, rel=0.02)
    # prior (1 observación) + barrido de 3 posiciones (2 observaciones)
    assert cal.scales["middle"] == pytest.approx((DEFAULT_DB_PER_10 + 2 * 2.5) / 3, rel=0.01)
    assert cal.observations["middle"] == 2


def test_learning_from_takes_moves_scale_toward_truth():
    cal = Calibration()
    est = cal.learn_from_takes(_curve({}), _curve({"treble": 30}), {"treble": 30})
    assert est["treble"] == pytest.approx(2.5, rel=0.02)
    assert DEFAULT_DB_PER_10 < cal.scales["treble"] < 2.5


def test_small_moves_are_not_learned():
    cal = Calibration()
    assert cal.learn_from_takes(_curve({}), _curve({"bass": 5}), {"bass": 5}) == {}
    assert cal.scales["bass"] == DEFAULT_DB_PER_10


def test_unexplained_change_is_rejected():
    cal = Calibration()
    noise = list(np.random.default_rng(0).normal(0, 3, len(CENTERS_HZ)))
    assert cal.learn_from_takes(_curve({}), noise, {"middle": 30}) == {}
    assert cal.history[-1]["used"] is False


def test_save_and_load_roundtrip_per_profile(tmp_path):
    path = tmp_path / "cal.json"
    a = Calibration(profile="MS 800")
    a.calibrate_sweep("bass", {30: _curve({"bass": -20}), 70: _curve({"bass": 20})})
    a.save(path)
    Calibration(profile="otro").save(path)
    b = Calibration.load(path, profile="MS 800")
    assert b.scales["bass"] == pytest.approx(a.scales["bass"])
    assert Calibration.load(path, profile="otro").scales["bass"] == DEFAULT_DB_PER_10


def test_missing_or_corrupt_file_gives_defaults(tmp_path):
    assert Calibration.load(tmp_path / "nope.json").scales["middle"] == DEFAULT_DB_PER_10
    bad = tmp_path / "bad.json"
    bad.write_text("{no es json")
    assert Calibration.load(bad).scales["middle"] == DEFAULT_DB_PER_10
