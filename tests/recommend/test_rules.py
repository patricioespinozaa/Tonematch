from tests.conftest import chord_like
from tonematch.analysis.compare import ToneDiff, compare
from tonematch.analysis.features import analyze
from tonematch.recommend.rules import suggest


def _diff(**overrides) -> ToneDiff:
    base = {
        "band_db": {"low": 0.0, "low_mid": 0.0, "mid": 0.0, "high_mid": 0.0, "presence": 0.0},
        "centroid_ratio": 1.0,
        "flatness_ratio": 1.0,
        "crest_db": 0.0,
    }
    base.update(overrides)
    return ToneDiff(**base)


def test_no_suggestions_within_threshold():
    assert (
        suggest(
            _diff(
                band_db={"low": 1.0, "low_mid": -1.5, "mid": 0.5, "high_mid": 0.0, "presence": 1.9}
            )
        )
        == []
    )


def test_missing_mids_suggests_raising_middle():
    s = suggest(
        _diff(band_db={"low": 0.0, "low_mid": 0.0, "mid": 4.5, "high_mid": 0.0, "presence": 0.0})
    )
    assert len(s) == 1
    assert s[0].control == "Middle" and s[0].action == "subir"
    assert s[0].knob_delta == 30


def test_suggestions_ordered_by_size():
    s = suggest(
        _diff(band_db={"low": -2.5, "low_mid": 0.0, "mid": 6.0, "high_mid": 0.0, "presence": 0.0})
    )
    assert [x.control for x in s] == ["Middle", "Bass"]
    assert [x.priority for x in s] == [1, 2]


def test_more_saturated_reference_suggests_more_gain():
    s = suggest(_diff(flatness_ratio=1.6))
    assert s[0].control == "Gain" and s[0].action == "subir"


def test_gain_goes_before_eq_even_with_large_band_diff():
    s = suggest(
        _diff(
            flatness_ratio=0.5,
            band_db={"low": 0.0, "low_mid": 0.0, "mid": 0.0, "high_mid": 15.0, "presence": 0.0},
        )
    )
    assert [(x.control, x.action) for x in s] == [("Gain", "bajar"), ("Treble", "subir")]


def test_end_to_end_brighter_and_driven_reference(sr):
    mine = analyze(chord_like(brightness=0.8), sr)
    ref = analyze(chord_like(brightness=2.0, drive=8.0), sr)
    controls = {(x.control, x.action) for x in suggest(compare(mine, ref))}
    assert ("Treble", "subir") in controls
    assert ("Gain", "subir") in controls
