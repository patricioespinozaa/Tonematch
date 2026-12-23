"""Tests of `web/static/js/range.js` (F0008), the arithmetic behind the waveform."""

import pytest


@pytest.mark.parametrize(
    ("expression", "start", "end"),
    [
        ("m.between(10, 20, 60)", 10, 20),
        ("m.between(20, 10, 60)", 10, 20),  # dragged to the left
        ("m.between(10, 10.2, 60)", 10, 11),  # never shorter than 1 s
        ("m.between(10, 9.9, 60)", 9, 10),
        ("m.between(59.8, 60, 60)", 59, None),  # the end of the file stays open
        ("m.between(0, 60, 60)", None, None),
        ("m.between(0.2, 0.3, 0.8)", None, None),  # file shorter than the minimum
        ("m.moveEdge({start: 10, end: 20}, 'start', 10.1, 60)", 10.1, 20),
        ("m.moveEdge({start: 10, end: 20}, 'start', 25, 60)", 19, 20),
        ("m.moveEdge({start: 10, end: 20}, 'end', 3, 60)", 10, 11),
        ("m.moveEdge({start: 10, end: 20}, 'end', 99, 60)", 10, None),
        ("m.moveEdge({start: 10, end: 20}, 'start', -5, 60)", None, 20),
        # Typed shorter than 1 s: an edge never moves against the direction asked for.
        ("m.moveEdge({start: 10, end: 10.6}, 'start', 10.1, 60)", 10, 10.6),
        ("m.moveEdge({start: 10, end: 10.6}, 'end', 10.5, 60)", 10, 10.6),
        ("m.moveEdge({start: 10, end: 10.6}, 'end', 10.7, 60)", 10, 10.7),
        ("m.moveEdge({start: 10, end: 10.04}, 'end', 9, 60)", 10, 10.1),
        ("m.moveEdge({start: 10, end: 10.04}, 'start', 11, 60)", 9.9, 10),
    ],
)
def test_ranges_stay_inside_the_file(run_js, expression, start, end):
    assert run_js("range.js", expression) == {"start": start, "end": end}


def test_resolve_gives_the_real_limits(run_js):
    assert run_js("range.js", "m.resolve(m.WHOLE, 8)") == {"start": 0, "end": 8, "length": 8}
    assert run_js("range.js", "m.resolve({start: 2, end: 99}, 8)") == {
        "start": 2,
        "end": 8,
        "length": 6,
    }
    assert run_js(
        "range.js", "[m.resolve({start: 5, end: 2}, 8), m.resolve({start: 9, end: null}, 8)]"
    ) == [
        None,
        None,
    ]


def test_nearest_edge_wins(run_js):
    assert run_js("range.js", "[95, 130, 200, 115, 290].map((x) => m.edgeAt(x, 100, 300, 22))") == [
        "start",
        None,
        None,
        "start",
        "end",
    ]
    # A range so narrow that both edges coincide can still be opened to either side.
    assert run_js("range.js", "[98, 103].map((x) => m.edgeAt(x, 100, 100, 22))") == ["start", "end"]


def test_switching_sides_keeps_the_distance_from_the_start(run_js):
    assert run_js("range.js", "[m.carryOver(3, 10), m.carryOver(8, 6)]") == [3, 0]


def test_changing_the_range_keeps_the_second_that_sounds(run_js):
    before = "{start: 10, end: 20}"
    assert run_js("range.js", f"m.keepPlace(4, {before}, {{start: 12, end: 20}})") == 2
    assert run_js("range.js", f"m.keepPlace(4, {before}, {{start: 16, end: 20}})") == 0


def test_peaks_cover_every_channel(run_js):
    assert run_js("range.js", "m.peaks([[0, -1, 0.5, 0], [0.25, 0, 0, 0.75]], 2)") == [1, 0.75]


def test_only_the_louder_side_is_lowered(run_js):
    assert run_js("range.js", "m.level([[9, 1, -1, 9]], 1, {start: 1, end: 3})") == 1
    assert run_js("range.js", "[m.matchGain(0.4, 0.1), m.matchGain(0.1, 0.4)]") == [0.25, 1]
    assert run_js("range.js", "[m.matchGain(0, 0.4), m.matchGain(0.4, 0)]") == [1, 1]
