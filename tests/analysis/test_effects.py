import numpy as np
import pytest

from tonematch.analysis.effects import DELAY_LAGS_S, MOD_RATES_HZ
from tonematch.analysis.features import analyze
from tonematch.evaluation.fx import Amp
from tonematch.evaluation.synth import performance

SR = 44_100


def test_delay_shows_as_autocorrelation_peak():
    dry = analyze(Amp(drive_db=6)(performance("staccato", seed=1, seconds=8)), SR)
    wet = analyze(Amp(drive_db=6, delay_ms=375)(performance("staccato", seed=1, seconds=8)), SR)
    diff = np.array(wet.delay_autocorr) - np.array(dry.delay_autocorr)
    assert DELAY_LAGS_S[int(np.argmax(diff))] * 1000 == pytest.approx(375, abs=10)
    assert diff.max() > 0.25


def test_tremolo_depth_and_rate_inside_sustained_notes():
    p = analyze(Amp(drive_db=6, tremolo_hz=5)(performance("sustained", seed=1, seconds=8)), SR)
    dry = analyze(Amp(drive_db=6)(performance("sustained", seed=1, seconds=8)), SR)
    gain = np.array(p.mod_amplitude_db) - np.array(dry.mod_amplitude_db)
    assert MOD_RATES_HZ[int(np.argmax(gain))] == pytest.approx(5.0, abs=0.25)
    assert gain.max() > 1.5


def test_short_notes_do_not_measure_modulation():
    p = analyze(Amp(drive_db=6)(performance("riff", seed=1, seconds=6)), SR)
    assert p.mod_notes == 0
