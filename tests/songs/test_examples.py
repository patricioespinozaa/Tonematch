"""The sheets in examples/songs/ are documentation: they must be right."""

from pathlib import Path

import pytest

from tonematch.service import load_song

EXAMPLES = sorted((Path(__file__).parents[2] / "examples" / "songs").glob("*.json"))


def test_there_are_six_examples():
    assert len(EXAMPLES) == 6


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda p: p.stem)
def test_examples_validate(path):
    assert load_song(path).issues == []
