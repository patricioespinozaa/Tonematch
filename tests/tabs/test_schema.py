"""Rules of the tab format (F0012, R-01, R-02 and R-15)."""

import json
from pathlib import Path

import pytest

from tonematch.tabs.schema import validate_tab

EXAMPLES = Path(__file__).parents[2] / "examples" / "tabs"
EXPECTED = json.loads((EXAMPLES / "invalid" / "expected.json").read_text(encoding="utf-8"))


def minimal() -> dict:
    return {
        "tab_version": "1.0",
        "title": "Prueba",
        "tuning": ["E", "A", "D", "G", "B", "E"],
        "base_bpm": 90,
        "tracks": [{"id": "g1", "name": "Guitarra 1"}],
        "measures": [{"number": 1}],
    }


def test_minimal_tab_is_valid():
    assert validate_tab(minimal()) == []


@pytest.mark.parametrize("path", sorted(EXAMPLES.glob("*.json")), ids=lambda p: p.name)
def test_examples_validate(path):
    assert validate_tab(json.loads(path.read_text(encoding="utf-8"))) == []


def test_every_invalid_example_has_its_expected_errors():
    files = {p.name for p in (EXAMPLES / "invalid").glob("*.json")} - {"expected.json"}
    assert files == set(EXPECTED)


@pytest.mark.parametrize("name", EXPECTED)
def test_invalid_examples_report_expected_errors(name):
    data = json.loads((EXAMPLES / "invalid" / name).read_text(encoding="utf-8"))
    assert [str(e) for e in validate_tab(data)] == EXPECTED[name]


def test_whole_floats_are_integers_and_booleans_are_not():
    # The browser cannot tell 1.0 from 1, so neither does Python.
    tab = minimal()
    tab["measures"] = [
        {"number": 1.0, "notes": [{"track": "g1", "slot": 2.0, "frets": [[6.0, "0"]]}]}
    ]
    assert validate_tab(tab) == []
    tab["measures"][0]["notes"][0]["slot"] = True
    assert [e.path for e in validate_tab(tab)] == ["measures[0].notes[0].slot"]
