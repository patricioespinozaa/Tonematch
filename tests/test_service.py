import functools

import numpy as np
import pytest
from scipy.io import wavfile

from tonematch.analysis.features import analyze
from tonematch.audio.io import resample
from tonematch.catalog.loader import load_catalog
from tonematch.catalog.patch import PatchBlock
from tonematch.evaluation.fx import Amp
from tonematch.evaluation.synth import SR, performance
from tonematch.recommend.calibration import Calibration
from tonematch.report import REPORT_VERSION, to_dict, to_markdown
from tonematch.service import (
    LIVE_WINDOW_S,
    LearnInput,
    Segment,
    SongStart,
    Target,
    compare_arrays,
    compare_live,
    run_comparison,
)


def test_run_comparison_with_files_and_segment(tmp_path):
    mine, ref = tmp_path / "mia.wav", tmp_path / "ref.wav"
    wavfile.write(mine, SR, Amp(drive_db=6)(performance("riff", seed=1, seconds=12)))
    wavfile.write(ref, SR, Amp(drive_db=6, middle_db=6)(performance("riff", seed=2, seconds=12)))
    result = run_comparison(mine, [ref], mine_segment=Segment(0.0, 11.5))
    assert result.mine.duration_s == pytest.approx(11.5, abs=0.01)
    assert [(s.control_id, s.action) for s in result.suggestions][:1] == [("middle", "subir")]

    report = to_dict(result, {"mine": "mia.wav", "reference": ["ref.wav"]})
    assert report["report_version"] == REPORT_VERSION == "0.5"
    assert len(report["curve"]["diff_db"]) == len(report["curve"]["fit_db"]) == 20
    assert report["summary"]["distance_db"] > 0
    assert set(report["summary"]["band_thresholds_db"]) == set(report["diff"]["band_db"])
    assert "Middle" in to_markdown(result, {"mine": "mia.wav", "reference": ["ref.wav"]})
    import json

    json.dumps(report, allow_nan=False)  # strict JSON: the browser rejects Infinity/NaN
    assert report["eq_fit"]["stderr_points"]["bass"] is None  # unselected knob


def test_each_reference_uses_its_own_segment(tmp_path):
    mine, long_ref, short_ref = (tmp_path / n for n in ("mia.wav", "larga.wav", "corta.wav"))
    take = performance("riff", seed=1, seconds=12)
    for path in (mine, long_ref, short_ref):
        wavfile.write(path, SR, take)
    segments = [Segment(2.0, 11.0), Segment(None, 6.0)]
    result = run_comparison(mine, [long_ref, short_ref], reference_segments=segments)
    durations = [r.duration_s for r in result.references]
    assert durations == pytest.approx([9.0, 6.0], abs=0.01)
    # A shared range still applies to every reference.
    shared = run_comparison(mine, [long_ref, short_ref], reference_segment=Segment(1.0, 6.0))
    assert [r.duration_s for r in shared.references] == pytest.approx([5.0, 5.0], abs=0.01)
    with pytest.raises(ValueError, match="un tramo por referencia"):
        run_comparison(mine, [long_ref, short_ref], reference_segments=segments[:1])


def test_run_comparison_requires_reference(tmp_path):
    with pytest.raises(ValueError):
        run_comparison(tmp_path / "x.wav", [])


def test_learning_updates_calibration_only_for_eq_moves():
    cal = Calibration()
    ref = Amp(drive_db=6, treble_db=7.5)(performance("riff", seed=9, seconds=12))
    before = compare_arrays(
        Amp(drive_db=6)(performance("riff", seed=1, seconds=12)), [ref], SR, calibration=cal
    )
    # I raised Treble 30 points and on my gear that is 7.5 dB (2.5 dB per 10 points).
    after_audio = Amp(drive_db=6, treble_db=7.5)(performance("riff", seed=2, seconds=12))
    learn = LearnInput(before.mine.curve_db, {"treble": 30})
    after = compare_arrays(after_audio, [ref], SR, calibration=cal, learn=learn)
    assert after.learned["treble"] > 1.8
    assert cal.scales["treble"] > 1.5

    cal2 = Calibration()
    skip = compare_arrays(
        after_audio,
        [ref],
        SR,
        calibration=cal2,
        learn=LearnInput(before.mine.curve_db, {"treble": 30}, other_changes=True),
    )
    assert skip.learned == {} and cal2.scales["treble"] == 1.5


def test_identical_audio_gives_no_suggestions():
    y = Amp(drive_db=6)(performance("riff", seed=1, seconds=8))
    result = compare_arrays(y, [y.copy()], SR)
    assert result.suggestions == []
    assert np.allclose(result.diff.curve_db, 0)


def test_report_includes_device(tmp_path):
    mine, ref = tmp_path / "mia.wav", tmp_path / "ref.wav"
    wavfile.write(mine, SR, Amp(drive_db=6)(performance("riff", seed=1, seconds=12)))
    wavfile.write(ref, SR, Amp(drive_db=6, middle_db=6)(performance("riff", seed=2, seconds=12)))
    sources = {"mine": "mia.wav", "reference": ["ref.wav"]}
    result = run_comparison(mine, [ref], patch="MS 800: Middle=50 > ZNR")
    report = to_dict(result, sources)
    assert report["device"]["patch"][0] == {"block": "MS 800", "params": {"MID": 50}}
    first = report["suggestions"][0]
    change = first["device"]["changes"][0]
    assert first["device"]["block"] == "MS 800" and change["param"] == "MID"
    assert change["to"] == 50 + first["knob_delta"] == 50 + first["device"]["learn_points"]
    assert "En el pedal: MS 800 · Middle: 50 → " in to_markdown(result, sources)


@functools.cache
def _live_target():
    ref = analyze(performance("riff", seed=2, seconds=12), SR)
    return Target([ref], None, None)


def _hum(seconds, level=0.01):
    t = np.arange(seconds * SR) / SR
    hiss = np.random.default_rng(0).normal(0, level / 10, len(t))
    return level * np.sin(2 * np.pi * 50 * t) + hiss


@pytest.mark.parametrize(
    ("level", "heard"), [(1e-4, "nothing"), (0.005, "steady"), (0.02, "steady"), (0.05, "steady")]
)
def test_live_ignores_hum_without_guitar(level, heard):
    update = compare_live(_hum(20, level), SR, _live_target())
    assert (update.signal_s, update.heard, update.comparison) == (0, heard, None)


def test_live_touching_the_strings_does_not_turn_the_hum_into_guitar():
    hum = _hum(20)
    hum[10 * SR] += 0.3
    assert compare_live(hum, SR, _live_target()).heard == "steady"


def test_live_does_not_count_the_hum_after_playing():
    y = 0.5 * performance("riff", seed=1, seconds=4)
    update = compare_live(np.concatenate([y, _hum(14, 0.005)]), SR, _live_target())
    assert 3 < update.signal_s < 6
    assert update.comparison is None


@pytest.mark.parametrize("hum", [0.0, 0.005, 0.02])
def test_live_pause_of_any_length_never_counts_as_guitar(hum):
    guitar = 0.5 * performance("riff", seed=1, seconds=8.5)
    for pause_s in (1, 2, 6, 11, 14, 18, 18.6, 19, 19.4):
        y = np.concatenate(
            [guitar, _hum(20, hum)[: int(pause_s * SR)] if hum else np.zeros(int(pause_s * SR))]
        )
        update = compare_live(y, SR, _live_target())
        assert update.signal_s < 10, pause_s
        # While there is enough guitar the result stays; later there is none.
        assert (update.comparison is not None) == (pause_s <= 11), pause_s


def test_live_does_not_need_loud_guitar_but_says_it():
    y = performance("riff", seed=1, seconds=10)
    update = compare_live(y / np.abs(y).max() * 0.02, SR, _live_target())
    assert update.heard == "low"
    assert update.comparison is not None


def test_live_saturated_input_asks_for_less_gain():
    y = np.clip(100 * performance("chords", seed=1, seconds=10), -1, 1)
    assert compare_live(y, SR, _live_target()).heard == "clipped"


@pytest.mark.parametrize("pattern", ["riff", "chords"])
def test_live_hears_a_guitar_with_a_lot_of_gain(pattern):
    y = Amp(drive_db=24)(performance(pattern, seed=1, seconds=10))
    assert compare_live(0.5 * y / np.abs(y).max(), SR, _live_target()).comparison is not None


def test_live_note_at_the_end_of_silence():
    y = np.zeros(20 * SR)
    y[-300:] = 0.5
    assert compare_live(y, SR, _live_target()).comparison is None


def test_live_uses_only_the_last_window():
    y = performance("riff", seed=1, seconds=30)
    update = compare_live(y, SR, _live_target())
    assert update.comparison.mine.duration_s == pytest.approx(LIVE_WINDOW_S, abs=1)


def test_live_accepts_the_rate_of_the_browser():
    y = resample(performance("riff", seed=1, seconds=12), SR, 48_000)
    update = compare_live(y, 48_000, _live_target())
    assert update.comparison.mine.duration_s == pytest.approx(12, abs=1)


def test_live_clipping_is_the_one_of_the_last_seconds():
    y = 0.5 * performance("riff", seed=1, seconds=6)
    y[SR] = 1.0
    assert compare_live(y, SR, _live_target()).heard == "guitar"
    y[-SR] = 1.0
    assert compare_live(y, SR, _live_target()).heard == "clipped"


def test_target_after_moving_a_knob_forgets_the_values():
    patch = [PatchBlock(load_catalog().find_effect("MS 800"), {"MID": 40})]
    song = SongStart("x.json", "X", "Y", "p", patch)
    moved = Target([], patch, song).after_a_change()
    assert [(b.effect.name, b.values) for b in moved.patch] == [("MS 800", {})]
    assert moved.song is None
    assert Target([], None, None).after_a_change().patch is None
