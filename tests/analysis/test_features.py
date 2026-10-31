import numpy as np
import pytest

from tests.conftest import chord_like, guitar_like
from tonematch.analysis.features import AnalysisError, analyze


def test_brighter_signal_has_higher_centroid(sr):
    dark = analyze(guitar_like(brightness=0.8), sr)
    bright = analyze(guitar_like(brightness=2.0), sr)
    assert bright.spectral_centroid_hz > dark.spectral_centroid_hz
    assert bright.band_levels_db["high_mid"] > dark.band_levels_db["high_mid"]


def test_levels_do_not_depend_on_volume(sr):
    y = guitar_like()
    loud, quiet = analyze(y, sr), analyze(y * 0.1, sr)
    for band in loud.band_levels_db:
        assert loud.band_levels_db[band] == pytest.approx(quiet.band_levels_db[band], abs=0.01)


def test_drive_on_chords_lowers_crest_and_raises_flatness(sr):
    clean = analyze(chord_like(), sr)
    driven = analyze(chord_like(drive=8.0), sr)
    assert driven.crest_factor_db < clean.crest_factor_db
    assert driven.spectral_flatness > clean.spectral_flatness


def test_silence_is_rejected(sr):
    with pytest.raises(AnalysisError):
        analyze(np.zeros(sr * 2, dtype=np.float32), sr)


def test_stereo_is_rejected(sr):
    with pytest.raises(AnalysisError):
        analyze(np.zeros((sr, 2), dtype=np.float32), sr)
