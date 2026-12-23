"""Live mode over HTTP (F0006): real server, audio sent as the browser does."""

import threading
import urllib.parse

import numpy as np
import pytest

from tests.web.test_server import _post, _wav
from tests.web.test_songs import call
from tonematch.evaluation.fx import Amp
from tonematch.evaluation.synth import SR, performance
from tonematch.web.live import MAX_BODY_BYTES, MAX_SESSIONS
from tonematch.web.server import make_server


@pytest.fixture(scope="module")
def base_url(tmp_path_factory):
    folder = tmp_path_factory.mktemp("live")
    server = make_server(port=0, calibration_path=folder / "c.json", songs_folder=folder)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="module")
def reference(tmp_path_factory):
    take = Amp(drive_db=6, middle_db=6)(performance("riff", seed=2, seconds=12))
    return ("reference", "orig.wav", _wav(tmp_path_factory.mktemp("ref"), "orig.wav", take))


@pytest.fixture
def session(base_url, reference):
    return start(base_url, reference)


def start(base_url, reference, fields=None):
    status, data = _post(base_url, fields or {}, [reference], path="/api/live/start")
    assert status == 200, data
    return data["session"]


def update(base_url, session, samples, headers=None, **more):
    """Send 2 s without playing and then the samples, in one channel."""
    quiet = 2 * SR
    fields = {"session": session, "rate": SR, "channels": 1, "quiet": quiet, **more}
    y = np.concatenate([np.zeros(quiet), np.clip(samples, -1, 1)])
    pcm = (y * 32767).astype("<i2").tobytes()
    return call(f"{base_url}/api/live/update?{urllib.parse.urlencode(fields)}", pcm, headers)


def test_updates_until_there_is_a_report(base_url, reference):
    session = start(base_url, reference, {"patch": "MS 800: Middle=40"})
    mine = Amp(drive_db=6)(performance("riff", seed=1, seconds=12))
    status, data = update(base_url, session, mine[: 4 * SR])
    assert status == 200, data
    assert 0 < data["signal_s"] <= 4
    assert data["report"] is None

    status, data = update(base_url, session, mine)
    assert status == 200, data
    report = data["report"]
    assert report["sources"] == {"mine": "En vivo", "reference": ["orig.wav"]}
    assert report["suggestions"][0]["device"]["text"].startswith("MS 800 · Middle: 40 → ")

    # Once a knob was moved, where it is now is not known.
    text = update(base_url, session, mine, moved=1)[1]["report"]["suggestions"][0]["device"]["text"]
    assert text.startswith("MS 800 · ")
    assert "40" not in text


def test_silence_is_not_an_error(base_url, reference):
    status, data = update(base_url, start(base_url, reference), np.zeros(SR))
    assert status == 200
    assert data == {"signal_s": 0.0, "heard": "nothing", "report": None}


@pytest.mark.parametrize(
    "wrong",
    [{"rate": r} for r in ("", "x", "0", "1000000", "-44100", "²")]
    + [{"channels": c} for c in ("0", "3", "")]
    + [{"quiet": q} for q in ("0", "-1", "9999999", "9" * 5000)],
)
def test_wrong_descriptions_of_the_audio_are_400(base_url, session, wrong):
    status, data = update(base_url, session, np.ones(10), **wrong)
    assert status == 400
    assert "No se entendió el audio" in data["detail"]


def test_two_channels(base_url, session):
    stereo = np.zeros((3 * SR, 2), "<i2")
    stereo[2 * SR :, 1] = 8000
    query = urllib.parse.urlencode({"session": session, "rate": SR, "channels": 2, "quiet": 2 * SR})
    status, data = call(f"{base_url}/api/live/update?{query}", stereo.tobytes())
    assert status == 200, data
    assert data["heard"] == "guitar"
    assert call(f"{base_url}/api/live/update?{query}", stereo.tobytes()[:-2])[0] == 400


def test_the_oldest_session_is_forgotten(base_url, reference):
    sessions = [start(base_url, reference) for _ in range(MAX_SESSIONS + 1)]
    assert update(base_url, sessions[-1], np.zeros(10))[0] == 200
    status, data = update(base_url, sessions[0], np.zeros(10))
    assert status == 404
    assert "Empieza a escuchar otra vez" in data["detail"]


def test_start_needs_a_reference_and_a_valid_patch(base_url, reference):
    status, data = _post(base_url, {"patch": "ZNR"}, [], path="/api/live/start")
    assert (status, data["detail"]) == (400, "Falta al menos una referencia.")
    status, data = _post(base_url, {"patch": "Nada"}, [reference], path="/api/live/start")
    assert status == 400


def test_other_websites_cannot_use_it(base_url, reference):
    session = start(base_url, reference)
    assert update(base_url, session, np.ones(10), headers={"Origin": "https://a.com"})[0] == 403


def test_limit_fits_a_whole_window():
    assert 2 * 2 * 22 * 192_000 < MAX_BODY_BYTES
