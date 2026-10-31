import pytest

from tests.conftest import guitar_like
from tonematch.analysis.compare import average_profiles, compare
from tonematch.analysis.features import analyze


def test_same_signal_has_zero_diff(sr):
    p = analyze(guitar_like(), sr)
    diff = compare(p, p)
    assert all(v == 0 for v in diff.band_db.values())
    assert diff.centroid_ratio == 1.0
    assert diff.crest_db == 0


def test_brighter_reference_gives_positive_treble_diff(sr):
    mine = analyze(guitar_like(brightness=0.8), sr)
    ref = analyze(guitar_like(brightness=2.0), sr)
    diff = compare(mine, ref)
    assert diff.band_db["high_mid"] > 0
    assert diff.centroid_ratio > 1


def test_average_of_one_profile_is_itself(sr):
    p = analyze(guitar_like(), sr)
    assert average_profiles([p]) is p


def test_average_requires_profiles():
    with pytest.raises(ValueError):
        average_profiles([])
