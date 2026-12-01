import numpy as np
import pytest

from tests.conftest import guitar_like
from tonematch.analysis.compare import compare
from tonematch.analysis.features import analyze
from tonematch.evaluation.fx import Amp
from tonematch.evaluation.synth import performance


def test_same_signal_has_zero_diff(sr):
    p = analyze(guitar_like(), sr)
    diff = compare(p, p)
    assert all(v == 0 for v in diff.band_db.values())
    assert np.allclose(diff.curve_db, 0)
    assert diff.centroid_ratio == 1.0
    assert diff.crest_db == 0
    assert diff.distance_db() == pytest.approx(0)


def test_brighter_reference_gives_positive_high_curve(sr):
    mine = analyze(guitar_like(brightness=0.8), sr)
    ref = analyze(guitar_like(brightness=2.0), sr)
    diff = compare(mine, ref)
    assert diff.band_db["high_mid"] > 0
    assert np.mean(diff.curve_db[-6:]) > np.mean(diff.curve_db[:6])


def test_requires_reference(sr):
    with pytest.raises(ValueError):
        compare(analyze(guitar_like(), sr), [])


def test_reference_disagreement_raises_uncertainty(sr):
    mine = analyze(Amp(drive_db=6)(performance("riff", seed=1, seconds=6)), sr)
    agree = [
        analyze(Amp(drive_db=6, treble_db=5)(performance("riff", seed=s, seconds=6)), sr)
        for s in (2, 3)
    ]
    disagree = [
        analyze(Amp(drive_db=6, treble_db=t)(performance("riff", seed=s, seconds=6)), sr)
        for s, t in ((2, 5), (3, -5))
    ]
    hi = slice(-5, None)
    assert np.mean(compare(mine, disagree).curve_sigma_db[hi]) > 2 * np.mean(
        compare(mine, agree).curve_sigma_db[hi]
    )


def test_other_octave_warns_and_downweights_low_bands(sr):
    mine = analyze(Amp(drive_db=6)(performance("riff", seed=1, seconds=6)), sr)
    ref = analyze(Amp(drive_db=6)(performance("riff", seed=2, seconds=6, transpose=12)), sr)
    diff = compare(mine, ref)
    assert diff.register_mismatch
    assert "registro" in diff.warnings[0]
    assert diff.curve_weight[0] < 0.1
