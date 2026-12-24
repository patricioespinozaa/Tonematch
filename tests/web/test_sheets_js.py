"""Pure parts of the song views (F0015): order of the list, tempo and drawing of a knob."""

import json

import pytest


def song(title, *slots):
    return {"title": title, "patches": [{"slot": s} for s in slots]}


def test_songs_go_by_memory_and_the_rest_last(run_js):
    songs = [song("Zeta", None), song("Alfa", None), song("B", 56, 55), song("C", 0), song("D", 52)]
    expression = "m.bySlot(songs).map((s) => [s.title, m.slotsOf(s)])"
    result = run_js("sheets/list.js", expression, f"const songs = {json.dumps(songs)}")
    assert result == [["C", [0]], ["D", [52]], ["B", [55, 56]], ["Alfa", []], ["Zeta", []]]


def test_tempo_names_the_measure_of_each_change(run_js):
    tempo = "[{from_measure: 1, bpm: 85}, {from_measure: 36, bpm: 68.5}]"
    assert run_js("sheets/draw.js", f"m.tempoText({tempo})") == (
        "85 BPM · 68,5 BPM desde el compás 36"
    )
    late = "[{from_measure: 5, bpm: 90}]"
    assert run_js("sheets/draw.js", f"m.tempoText({late})") == "90 BPM desde el compás 5"


def test_knob_turns_from_0_to_10(run_js):
    zero, middle, full = run_js("sheets/draw.js", "[0, 5, 10].map(m.knobPaths)")
    assert "value" not in zero or zero["value"] is None
    assert zero["mark"].endswith("L22.1 41.9")  # bottom left
    assert middle["value"] == "M15.0 49.0A24 24 0 0 1 32.0 8.0"  # up
    assert full["value"] == full["track"] == "M15.0 49.0A24 24 0 1 1 49.0 49.0"


@pytest.mark.parametrize("value", [-1, 10.5, 40])
def test_knob_with_another_scale_has_no_position(run_js, value):
    assert set(run_js("sheets/draw.js", f"m.knobPaths({value})")) == {"track"}


def test_name_of_a_sheet_in_the_address(run_js):
    names = run_js("sheets/api.js", 'm.sheetHash("mi ficha/1", true)')
    assert names == "#ficha/mi%20ficha%2F1/editar"
