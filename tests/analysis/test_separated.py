from dataclasses import replace

import numpy as np
import pytest

from tonematch.analysis.features import analyze
from tonematch.analysis.separated import (
    analyze_separated,
    combined_noise_db,
    low_end_is_masked,
    separation_noise_db,
)
from tonematch.analysis.spectrum import CENTERS_HZ
from tonematch.evaluation.synth import SR, performance

LOW = CENTERS_HZ <= 200


@pytest.fixture(scope="module")
def guitar():
    return performance("riff", seed=1, seconds=8)


@pytest.fixture(scope="module")
def bass():
    return performance("riff", seed=2, seconds=8, transpose=-12, brightness=0.1)


def test_a_guitar_alone_adds_no_uncertainty(guitar):
    assert separation_noise_db(guitar, guitar, SR) == pytest.approx(0, abs=1e-6)
    short = guitar[: 3 * SR]  # its own noise is high, but no instrument covers it
    assert not low_end_is_masked(combined_noise_db([analyze_separated(short, short, SR)]))


def test_uncertainty_grows_with_the_other_instruments_and_only_where_they_are(guitar, bass):
    soft, loud = (separation_noise_db(guitar, guitar + g * bass, SR) for g in (0.1, 4))
    assert soft[LOW].max() < 0.2
    assert loud[LOW].min() > 2
    assert loud[CENTERS_HZ > 3000].max() < 1


def test_only_the_uncertainty_of_the_profile_changes(guitar, bass):
    alone, masked = analyze(guitar, SR), analyze_separated(guitar, guitar + 4 * bass, SR)
    assert replace(masked, separation_noise_db=[]) == alone
    assert low_end_is_masked(combined_noise_db([masked]))


def test_more_songs_do_not_lower_the_uncertainty_and_an_isolated_guitar_does(guitar, bass):
    alone, masked = analyze(guitar, SR), analyze_separated(guitar, guitar + 4 * bass, SR)
    one = combined_noise_db([masked])
    assert combined_noise_db([masked] * 3) == pytest.approx(one)
    assert combined_noise_db([masked, alone]) == pytest.approx(one / 2)
    assert combined_noise_db([masked, alone, alone]) == pytest.approx(0)


def test_the_song_can_be_longer_or_have_no_low_end_of_the_guitar(guitar):
    longer = np.concatenate([guitar, np.zeros(5000, np.float32)])
    assert np.isfinite(separation_noise_db(guitar * 1e-6, longer, SR)).all()
