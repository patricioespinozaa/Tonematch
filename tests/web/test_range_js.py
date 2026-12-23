"""Tests of `web/static/js/range.js` (F0008), the arithmetic behind the waveform.

They run in Node, which is not a dependency of the project: without it they are skipped.
"""

import json
import shutil
import subprocess
from importlib import resources

import pytest

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="Node is not installed")


@pytest.fixture(scope="module")
def run_js(tmp_path_factory):
    """Evaluate an expression with the functions of the module as `r`."""
    source = resources.files("tonematch.web").joinpath("static", "js", "range.js").read_bytes()
    # The .mjs suffix makes every Node version read it as a module.
    module = tmp_path_factory.mktemp("js") / "range.mjs"
    module.write_bytes(source)

    def run(expression: str):
        script = f"import * as r from {json.dumps(module.as_uri())};"
        script += f"console.log(JSON.stringify({expression}));"
        result = subprocess.run(
            [NODE, "--input-type=module", "-e", script],
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        assert result.returncode == 0, result.stderr
        return json.loads(result.stdout)

    return run


@pytest.mark.parametrize(
    ("expression", "start", "end"),
    [
        ("r.between(10, 20, 60)", 10, 20),
        ("r.between(20, 10, 60)", 10, 20),  # dragged to the left
        ("r.between(10, 10.2, 60)", 10, 11),  # never shorter than 1 s
        ("r.between(10, 9.9, 60)", 9, 10),
        ("r.between(59.8, 60, 60)", 59, None),  # the end of the file stays open
        ("r.between(0, 60, 60)", None, None),
        ("r.between(0.2, 0.3, 0.8)", None, None),  # file shorter than the minimum
        ("r.moveEdge({start: 10, end: 20}, 'start', 10.1, 60)", 10.1, 20),
        ("r.moveEdge({start: 10, end: 20}, 'start', 25, 60)", 19, 20),
        ("r.moveEdge({start: 10, end: 20}, 'end', 3, 60)", 10, 11),
        ("r.moveEdge({start: 10, end: 20}, 'end', 99, 60)", 10, None),
        ("r.moveEdge({start: 10, end: 20}, 'start', -5, 60)", None, 20),
    ],
)
def test_ranges_stay_inside_the_file(run_js, expression, start, end):
    assert run_js(expression) == {"start": start, "end": end}


def test_resolve_gives_the_real_limits(run_js):
    assert run_js("r.resolve(r.WHOLE, 8)") == {"start": 0, "end": 8, "length": 8}
    assert run_js("r.resolve({start: 2, end: 99}, 8)") == {"start": 2, "end": 8, "length": 6}
    assert run_js("[r.resolve({start: 5, end: 2}, 8), r.resolve({start: 9, end: null}, 8)]") == [
        None,
        None,
    ]


def test_nearest_edge_wins(run_js):
    assert run_js("[95, 130, 200, 115, 290].map((x) => r.edgeAt(x, 100, 300, 22))") == [
        "start",
        None,
        None,
        "start",
        "end",
    ]
    # A range so narrow that both edges coincide can still be opened to either side.
    assert run_js("[98, 103].map((x) => r.edgeAt(x, 100, 100, 22))") == ["start", "end"]


def test_switching_sides_keeps_the_distance_from_the_start(run_js):
    assert run_js("[r.carryOver(3, 10), r.carryOver(8, 6)]") == [3, 0]


def test_changing_the_range_keeps_the_second_that_sounds(run_js):
    before = "{start: 10, end: 20}"
    assert run_js(f"r.keepPlace(4, {before}, {{start: 12, end: 20}})") == 2
    assert run_js(f"r.keepPlace(4, {before}, {{start: 16, end: 20}})") == 0


def test_peaks_cover_every_channel(run_js):
    assert run_js("r.peaks([[0, -1, 0.5, 0], [0.25, 0, 0, 0.75]], 2)") == [1, 0.75]


def test_only_the_louder_side_is_lowered(run_js):
    assert run_js("r.level([[9, 1, -1, 9]], 1, {start: 1, end: 3})") == 1
    assert run_js("[r.matchGain(0.4, 0.1), r.matchGain(0.1, 0.4)]") == [0.25, 1]
    assert run_js("[r.matchGain(0, 0.4), r.matchGain(0.4, 0)]") == [1, 1]
