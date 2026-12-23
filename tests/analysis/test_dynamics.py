import pytest

from tonematch.analysis.dynamics import Dynamics, analyze_dynamics
from tonematch.evaluation.fx import Amp
from tonematch.evaluation.synth import performance


def _dyn(amp, pattern="staccato", seed=1):
    return analyze_dynamics(amp(performance(pattern, seed=seed, seconds=8)), 44_100)[0]


def test_dry_staccato_is_recognized_as_dry():
    d = _dyn(Amp(drive_db=6))
    assert d.reverb_s == 0.0
    assert d.dry_gaps >= 3


@pytest.mark.parametrize(
    ("late_notes", "dry_gaps", "expected"),
    [
        (3, 31, 0.0),  # pocas colas sueltas en una toma seca
        (4, 4, 0.0),  # empate: no hay evidencia de reverb
        (12, 1, 2.0),  # casi todas las notas dejan cola
        (3, 2, 2.0),  # muy pocos silencios secos para afirmar que es seca
    ],
)
def test_reverb_needs_more_tails_than_dry_gaps(late_notes, dry_gaps, expected):
    d = Dynamics(7.0, 20.0, 28.0, 30.0, 50, late_notes, dry_gaps)
    assert d.reverb_s == expected


def test_reverb_tail_estimates_rt60():
    d = _dyn(Amp(drive_db=6, reverb_rt60=1.8))
    assert d.reverb_s == pytest.approx(1.8, rel=0.35)


def test_compressor_narrows_level_range_and_adds_sustain():
    clean, comp = _dyn(Amp(drive_db=6)), _dyn(Amp(drive_db=6, comp=True))
    assert comp.level_range_db < clean.level_range_db - 2
    assert comp.sustain_decay_db_s < clean.sustain_decay_db_s


def test_onsets_are_returned_in_seconds():
    d, onsets = analyze_dynamics(
        Amp(drive_db=6)(performance("staccato", seed=1, seconds=8)), 44_100
    )
    assert d.notes == len(onsets)
    assert 0 <= onsets[0] < 0.2 and onsets[-1] < 8
