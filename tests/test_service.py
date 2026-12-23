import numpy as np
import pytest
from scipy.io import wavfile

from tonematch.evaluation.fx import Amp
from tonematch.evaluation.synth import SR, performance
from tonematch.recommend.calibration import Calibration
from tonematch.report import REPORT_VERSION, to_dict, to_markdown
from tonematch.service import LearnInput, Segment, compare_arrays, run_comparison


def test_run_comparison_with_files_and_segment(tmp_path):
    mine, ref = tmp_path / "mia.wav", tmp_path / "ref.wav"
    wavfile.write(mine, SR, Amp(drive_db=6)(performance("riff", seed=1, seconds=12)))
    wavfile.write(ref, SR, Amp(drive_db=6, middle_db=6)(performance("riff", seed=2, seconds=12)))
    result = run_comparison(mine, [ref], mine_segment=Segment(0.0, 11.5))
    assert result.mine.duration_s == pytest.approx(11.5, abs=0.01)
    assert [(s.control_id, s.action) for s in result.suggestions][:1] == [("middle", "subir")]

    report = to_dict(result, {"mine": "mia.wav", "reference": ["ref.wav"]})
    assert report["report_version"] == REPORT_VERSION == "0.4"
    assert len(report["curve"]["diff_db"]) == len(report["curve"]["fit_db"]) == 20
    assert report["summary"]["distance_db"] > 0
    assert set(report["summary"]["band_thresholds_db"]) == set(report["diff"]["band_db"])
    assert "Middle" in to_markdown(result, {"mine": "mia.wav", "reference": ["ref.wav"]})
    import json

    json.dumps(report, allow_nan=False)  # JSON estricto: el navegador no acepta Infinity/NaN
    assert report["eq_fit"]["stderr_points"]["bass"] is None  # perilla no seleccionada


def test_run_comparison_requires_reference(tmp_path):
    with pytest.raises(ValueError):
        run_comparison(tmp_path / "x.wav", [])


def test_learning_updates_calibration_only_for_eq_moves():
    cal = Calibration()
    ref = Amp(drive_db=6, treble_db=7.5)(performance("riff", seed=9, seconds=12))
    before = compare_arrays(
        Amp(drive_db=6)(performance("riff", seed=1, seconds=12)), [ref], SR, calibration=cal
    )
    # Subí Treble 30 puntos y en mi equipo eso son 7,5 dB (2,5 dB por 10 puntos).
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
