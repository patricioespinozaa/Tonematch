"""Integration tests of the local server (F0007): real server on a free port."""

import json
import threading
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from tests.conftest import SR, chord_like
from tonematch.evaluation.fx import Amp
from tonematch.evaluation.synth import performance
from tonematch.recommend.calibration import Calibration
from tonematch.service import Segment
from tonematch.web import server
from tonematch.web.server import BadRequest, make_server, parse_ref_segments


@pytest.fixture(scope="module")
def calibration_path(tmp_path_factory):
    return tmp_path_factory.mktemp("cal") / "calibration.json"


@pytest.fixture(scope="module")
def base_url(calibration_path):
    http_server = make_server(port=0, calibration_path=calibration_path)
    thread = threading.Thread(target=http_server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{http_server.server_address[1]}"
    http_server.shutdown()
    http_server.server_close()


def _wav(tmp_path, name, samples):
    path = tmp_path / name
    wavfile.write(path, SR, samples)
    return path.read_bytes()


def _multipart(fields: dict, files: list[tuple[str, str, bytes]]) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
        )
    for field, filename, data in files:
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'
            f"Content-Type: audio/wav\r\n\r\n".encode()
            + data
            + b"\r\n"
        )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def _post(base_url, fields, files, path="/api/compare"):
    body, ctype = _multipart(fields, files)
    req = urllib.request.Request(
        f"{base_url}{path}", data=body, method="POST", headers={"Content-Type": ctype}
    )
    try:
        with urllib.request.urlopen(req) as res:
            return res.status, json.loads(res.read())
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read())


def test_index_and_assets_are_served(base_url):
    for path, ctype in [("/", "text/html"), ("/app.js", "javascript"), ("/app.css", "text/css")]:
        with urllib.request.urlopen(base_url + path) as res:
            assert res.status == 200
            assert ctype in res.headers["Content-Type"]


def test_every_script_module_is_served(base_url):
    """A module missing from the allowlist would leave the whole page without scripts."""
    static = Path(server.__file__).parent / "static"
    modules = [p.relative_to(static).as_posix() for p in static.rglob("*.js")]
    assert "js/upload.js" in modules
    for name in modules:
        with urllib.request.urlopen(f"{base_url}/{name}") as res:
            assert "javascript" in res.headers["Content-Type"]
            assert res.read() == (static / name).read_bytes()


def test_unknown_path_is_404(base_url):
    with pytest.raises(urllib.error.HTTPError) as exc:
        urllib.request.urlopen(base_url + "/../pyproject.toml")
    assert exc.value.code == 404


def test_compare_returns_report_with_summary(base_url, tmp_path):
    mine = _wav(tmp_path, "mia.wav", chord_like(brightness=0.8))
    ref1 = _wav(tmp_path, "r1.wav", chord_like(brightness=2.0, drive=8.0))
    ref2 = _wav(tmp_path, "r2.wav", chord_like(brightness=1.8, drive=6.0))
    status, report = _post(
        base_url,
        {"start": "0", "end": "1,5"},
        [
            ("mine", "mi toma.wav", mine),
            ("reference", "original.wav", ref1),
            ("reference", "cover.wav", ref2),
        ],
    )
    assert status == 200, report
    assert report["report_version"] == "0.5"
    assert len(report["curve"]["diff_db"]) == 20
    assert "effects" in report and "calibration" in report
    assert report["sources"] == {"mine": "mi toma.wav", "reference": ["original.wav", "cover.wav"]}
    assert set(report["diff"]["band_db"]) == {"low", "low_mid", "mid", "high_mid", "presence"}
    assert report["summary"]["suggestion_count"] == len(report["suggestions"]) > 0
    assert report["suggestions"][0]["control_id"] == "gain"


def test_missing_reference_is_400(base_url, tmp_path):
    mine = _wav(tmp_path, "mia.wav", chord_like())
    status, body = _post(base_url, {}, [("mine", "mia.wav", mine)])
    assert status == 400
    assert body["detail"] == "Falta al menos una referencia."


def test_silence_reports_file_name_without_internal_prefix(base_url, tmp_path):
    mine = _wav(tmp_path, "mia.wav", np.zeros(SR * 2, dtype=np.float32))
    ref = _wav(tmp_path, "r.wav", chord_like())
    status, body = _post(base_url, {}, [("mine", "mia.wav", mine), ("reference", "r.wav", ref)])
    assert status == 400
    assert body["detail"].startswith("mia.wav:")
    assert "silencio" in body["detail"]


def test_unsupported_format_is_400(base_url, tmp_path):
    ref = _wav(tmp_path, "r.wav", chord_like())
    status, body = _post(
        base_url, {}, [("mine", "notas.txt", b"hola"), ("reference", "r.wav", ref)]
    )
    assert status == 400
    assert "formato no admitido" in body["detail"]


def test_inverted_segment_is_400(base_url, tmp_path):
    w = _wav(tmp_path, "a.wav", chord_like())
    status, body = _post(
        base_url, {"start": "5", "end": "2"}, [("mine", "a.wav", w), ("reference", "b.wav", w)]
    )
    assert status == 400
    assert "mayor que el inicio" in body["detail"]


def test_each_reference_is_analyzed_on_its_own_segment(base_url, tmp_path):
    silence = np.zeros(SR * 3, dtype=np.float32)
    take = chord_like()
    ref_a = _wav(tmp_path, "a.wav", np.concatenate([take, silence]))
    ref_b = _wav(tmp_path, "b.wav", np.concatenate([silence, take]))
    files = [
        ("mine", "mia.wav", _wav(tmp_path, "mia.wav", take)),
        ("reference", "a.wav", ref_a),
        ("reference", "b.wav", ref_b),
    ]
    end = len(take) / SR
    good = json.dumps([[None, end], [3, 3 + end]])
    status, report = _post(base_url, {"ref_segments": good}, files)
    assert status == 200, report
    # Swapped, each reference is silent in its range: the ranges follow the order of the files.
    status, body = _post(base_url, {"ref_segments": json.dumps([[4, None], [0, 2]])}, files)
    assert status == 400 and body["detail"].startswith("a.wav:")


def test_empty_reference_does_not_shift_the_segments(base_url, tmp_path):
    silence = np.zeros(SR * 3, dtype=np.float32)
    take = chord_like()
    late = _wav(tmp_path, "b.wav", np.concatenate([silence, take]))
    files = [
        ("mine", "mia.wav", _wav(tmp_path, "mia.wav", take)),
        ("reference", "vacia.wav", b""),
        ("reference", "b.wav", late),
    ]
    status, report = _post(base_url, {"ref_segments": "[[0, 2], [3, null]]"}, files)
    assert status == 200, report
    assert report["sources"]["reference"] == ["b.wav"]


def test_ref_segments_are_parsed_in_order():
    assert parse_ref_segments("[[1.5, 4], [null, null]]", ["a.wav", "b.wav"]) == [
        Segment(1.5, 4.0),
        Segment(None, None),
    ]
    assert parse_ref_segments(None, ["a.wav"]) is None


@pytest.mark.parametrize(
    "raw",
    [
        "{no json",
        "{}",
        "[]",
        "[[0, 1], [0, 1]]",
        "[5]",
        "[[1]]",
        '[["1", 2]]',
        "[[true, 2]]",
        "[[-1, 2]]",
        "[[NaN, 2]]",
        "[[0, 1e999]]",
        "[[1" + "0" * 400 + ", null]]",
    ],
)
def test_invalid_ref_segments_are_rejected(raw):
    with pytest.raises(BadRequest, match="no son válidos"):
        parse_ref_segments(raw, ["a.wav"])


def test_inverted_ref_segment_names_the_file():
    with pytest.raises(BadRequest, match=r"b\.wav: .*mayor que el inicio"):
        parse_ref_segments("[[0, 1], [5, 2]]", ["a.wav", "b.wav"])


def test_segment_that_is_not_a_number_is_400(base_url, tmp_path):
    w = _wav(tmp_path, "a.wav", chord_like())
    status, body = _post(
        base_url, {"start": "nan"}, [("mine", "a.wav", w), ("reference", "b.wav", w)]
    )
    assert status == 400 and "número de segundos" in body["detail"]


def test_learning_from_previous_take_saves_calibration(base_url, tmp_path, calibration_path):
    ref = _wav(
        tmp_path, "ref.wav", Amp(drive_db=6, middle_db=7.5)(performance("riff", seed=9, seconds=12))
    )
    take1 = _wav(tmp_path, "t1.wav", Amp(drive_db=6)(performance("riff", seed=1, seconds=12)))
    status, first = _post(base_url, {}, [("mine", "t1.wav", take1), ("reference", "ref.wav", ref)])
    assert status == 200
    take2 = _wav(
        tmp_path, "t2.wav", Amp(drive_db=6, middle_db=7.5)(performance("riff", seed=2, seconds=12))
    )
    learn = json.dumps(
        {
            "previous_mine_curve": first["curve"]["mine_db"],
            "applied": [{"control_id": "middle", "points": 30}],
        }
    )
    status, second = _post(
        base_url, {"learn": learn}, [("mine", "t2.wav", take2), ("reference", "ref.wav", ref)]
    )
    assert status == 200, second
    assert second["calibration"]["learned_now"]["middle"] > 1.5
    assert Calibration.load(calibration_path).observations["middle"] >= 1


def test_invalid_learn_data_is_400(base_url, tmp_path):
    w = _wav(tmp_path, "a.wav", chord_like())
    status, body = _post(
        base_url, {"learn": "{no json"}, [("mine", "a.wav", w), ("reference", "b.wav", w)]
    )
    assert status == 400 and "aprendizaje" in body["detail"]


def test_patch_gives_real_parameters(base_url, tmp_path):
    mine = _wav(tmp_path, "mia.wav", chord_like(brightness=0.8))
    ref = _wav(tmp_path, "r.wav", chord_like(brightness=2.0, drive=8.0))
    status, report = _post(
        base_url,
        {"patch": "NYC Muff: Sustain=40 > ZNR"},
        [("mine", "mia.wav", mine), ("reference", "r.wav", ref)],
    )
    assert status == 200, report
    assert report["suggestions"][0]["device"]["text"].startswith("NYC Muff · Sustain: 40 → ")


def test_patch_typo_is_400(base_url, tmp_path):
    w = _wav(tmp_path, "a.wav", chord_like())
    status, body = _post(
        base_url, {"patch": "NYC Muf"}, [("mine", "a.wav", w), ("reference", "b.wav", w)]
    )
    assert status == 400 and "¿Quisiste decir NYC Muff?" in body["detail"]
