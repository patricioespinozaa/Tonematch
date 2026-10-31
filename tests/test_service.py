import pytest
from scipy.io import wavfile

from tests.conftest import SR, chord_like
from tonematch.report import to_dict
from tonematch.service import Segment, run_comparison


def test_run_comparison_with_files_and_segment(tmp_path):
    mine, ref = tmp_path / "mia.wav", tmp_path / "ref.wav"
    wavfile.write(mine, SR, chord_like(brightness=0.8))
    wavfile.write(ref, SR, chord_like(brightness=2.0))
    result = run_comparison(mine, [ref], mine_segment=Segment(0.0, 1.5))
    assert result.mine.duration_s == pytest.approx(1.5, abs=0.01)
    assert result.diff.band_db["high_mid"] > 0

    report = to_dict(
        result.mine,
        result.reference,
        result.diff,
        result.suggestions,
        {"mine": "mia.wav", "reference": ["ref.wav"]},
    )
    assert report["summary"]["mean_abs_db"] > 0


def test_run_comparison_requires_reference(tmp_path):
    with pytest.raises(ValueError):
        run_comparison(tmp_path / "x.wav", [])
