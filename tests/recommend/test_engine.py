"""Engine rules on hand-built differences (without audio)."""

from dataclasses import replace

import numpy as np

from tonematch.analysis.compare import ToneDiff
from tonematch.analysis.spectrum import CENTERS_HZ, FREQ_WEIGHT
from tonematch.recommend.engine import recommend
from tonematch.recommend.eq_model import CONTROLS, response_db

N = len(CENTERS_HZ)


def _diff(curve=None, **kw) -> ToneDiff:
    curve = np.zeros(N) if curve is None else np.asarray(curve)
    base = ToneDiff(
        band_db={b: 0.0 for b in ("low", "low_mid", "mid", "high_mid", "presence")},
        centroid_ratio=1.0,
        flatness_ratio=1.0,
        crest_db=0.0,
        curve_db=list(curve),
        curve_sigma_db=[0.8] * N,
        curve_weight=list(FREQ_WEIGHT),
        band_sigma_db={b: 0.5 for b in ("low", "low_mid", "mid", "high_mid", "presence")},
        reverb_mine_s=0.0,
        reverb_ref_s=0.0,
        delay_ms=300.0,
    )
    return replace(base, **kw)


def _eq_curve(points):
    d = response_db(points, {c: 1.5 for c in CONTROLS}, CENTERS_HZ)
    return d - np.average(d, weights=FREQ_WEIGHT)


def ids(rec):
    return [(s.control_id, s.action) for s in rec.suggestions]


def test_nothing_to_change():
    rec = recommend(_diff())
    assert rec.suggestions == []


def test_clipping_and_sustain_means_more_gain_first():
    rec = recommend(
        _diff(_eq_curve({"treble": 30}), crest_db=-8, sustain_ratio=0.2, level_range_db=-4)
    )
    assert ids(rec)[0] == ("gain", "subir")
    assert rec.suggestions[0].priority == 1
    eq = [s for s in rec.suggestions if s.category == "eq"]
    assert eq and all(s.after_gain for s in eq)


def test_cleaner_reference_means_less_gain():
    rec = recommend(_diff(crest_db=9, sustain_ratio=3.0, level_range_db=4))
    assert ids(rec) == [("gain", "bajar")]


def test_compression_is_not_confused_with_gain():
    rec = recommend(_diff(crest_db=8, sustain_ratio=0.3, level_range_db=-4.5))
    assert ids(rec) == [("compressor", "subir")]


def test_eq_suggestion_with_points_and_reason():
    rec = recommend(_diff(_eq_curve({"middle": 30})))
    assert ids(rec) == [("middle", "subir")]
    assert rec.suggestions[0].knob_delta == 30
    assert "Middle" in rec.suggestions[0].reason


def test_residual_becomes_graphic_eq():
    curve = np.zeros(N)
    curve[11] = 5.0  # 1.25 kHz, which no knob explains on its own
    rec = recommend(_diff(curve))
    g = [s for s in rec.suggestions if s.control_id == "graphic_eq"]
    assert g and g[0].action == "subir" and "1,2 kHz" in g[0].value


def test_effects():
    rec = recommend(
        _diff(
            reverb_mine_s=0.0,
            reverb_ref_s=1.8,
            delay_ms=375,
            delay_strength=0.5,
            delay_ref_level=0.5,
            modulation_measured=True,
            tremolo_hz=5.0,
            tremolo_db=2.5,
        )
    )
    got = {s.control_id: s for s in rec.suggestions}
    assert got["reverb"].action == "subir" and got["reverb"].value_num == 1.8
    assert got["delay"].value_num == 375
    assert got["modulation"].control == "Trémolo"
    # The EQ is marked as less reliable.
    assert any("Ajusta el efecto antes que la ecualización" in w for w in rec.warnings)


def test_effects_go_after_the_gain_and_before_the_eq():
    """The list follows the warnings: what changes the whole spectrum goes first (B0006)."""
    delay = {"delay_ms": 375, "delay_strength": 0.5, "delay_ref_level": 0.5}
    curve = _eq_curve({"middle": 40})
    assert [c for c, _ in ids(recommend(_diff(curve, **delay)))] == ["delay", "middle"]
    dirty = recommend(_diff(curve, crest_db=-8, sustain_ratio=0.2, level_range_db=-4, **delay))
    assert [c for c, _ in ids(dirty)] == ["gain", "delay", "middle"]
    assert [s.priority for s in dirty.suggestions] == [1, 2, 3]


def test_unmeasurable_effects_are_explained():
    rec = recommend(_diff(reverb_mine_s=None, reverb_ref_s=None))
    assert any("reverb" in n for n in rec.notes)
    assert any("modulación" in n for n in rec.notes)


def test_register_mismatch_blocks_weak_eq():
    rec = recommend(
        _diff(
            _eq_curve({"presence": -25}),
            register_mismatch=True,
            curve_sigma_db=[1.6] * N,
            warnings=["registro"],
        )
    )
    assert not [s for s in rec.suggestions if s.category in ("eq", "graphic_eq")]


def test_bass_covered_by_a_song_is_never_certain():
    covered = recommend(_diff(low_end_masked=True))
    assert any("No se puede saber si necesitas mover Bass" in n for n in covered.notes)
    moved = recommend(_diff(_eq_curve({"bass": 40}), low_end_masked=True))
    assert [(s.control_id, s.confidence) for s in moved.suggestions] == [("bass", "baja")]
    assert any("El cambio de Bass es poco fiable" in n for n in moved.notes)
    assert not any("Bass" in n for n in recommend(_diff()).notes)
