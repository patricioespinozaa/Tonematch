"""Song sheets over HTTP (F0013): real server with its own sheets folder."""

import json
import threading
import urllib.error
import urllib.request

import pytest

from tests.conftest import chord_like
from tests.web.test_server import _post, _wav
from tonematch.songs.io import create_sheet, read_sheet, save_sheet
from tonematch.web.server import make_server


@pytest.fixture
def folder(tmp_path):
    path = create_sheet("loser", tmp_path / "songs")
    data = read_sheet(path)
    data["title"] = "Loser"
    data["patches"][0]["chain"] = [{"block": "NYC Muff", "params": {"Sustain": 40}}]
    save_sheet(path, data)
    return path.parent


@pytest.fixture
def base_url(tmp_path, folder):
    server = make_server(port=0, calibration_path=tmp_path / "c.json", songs_folder=folder)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


def call(url, data=None, headers=None):
    body = json.dumps(data).encode() if isinstance(data, (dict, list)) else data
    request = urllib.request.Request(url, data=body, headers=headers or {})
    try:
        with urllib.request.urlopen(request) as res:
            return res.status, json.loads(res.read())
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read())


def test_list_has_valid_and_broken_sheets(base_url, folder):
    (folder / "rota.json").write_text("{}")
    status, data = call(f"{base_url}/api/songs")
    assert status == 200
    [song] = data["songs"]
    assert (song["name"], song["title"]) == ("loser", "Loser")
    assert song["patches"][0]["chain"] == ["NYC Muff"]
    assert data["invalid"] == ["rota"]


def test_compare_from_a_sheet_and_save(base_url, folder, tmp_path):
    files = [
        ("mine", "mia.wav", _wav(tmp_path, "mia.wav", chord_like(brightness=0.8))),
        ("reference", "r.wav", _wav(tmp_path, "r.wav", chord_like(brightness=2.0, drive=8.0))),
    ]
    status, report = _post(base_url, {"song": "loser", "song_patch": "principal"}, files)
    assert status == 200, report
    assert report["song"]["patch"] == "principal"
    assert report["suggestions"][0]["device"]["text"].startswith("NYC Muff · Sustain: 40 → ")

    order = {"song": "loser", "report": report, "changes": [1]}
    status, result = call(f"{base_url}/api/songs/apply", order)
    assert status == 200, result
    assert result["saved"][0].startswith("NYC Muff · Sustain: 40 → ")
    sheet = read_sheet(folder / "loser.json")
    assert sheet["patches"][0]["chain"][0]["params"]["Sustain"] > 40

    status, body = _post(base_url, {"song": "loser", "song_patch": "otro"}, files)
    assert status == 400
    assert "no tiene el patch" in body["detail"]


@pytest.mark.parametrize("name", ["../fuera", "/etc/hostname", "loser.json", "", None, 3])
def test_only_sheets_of_the_folder_can_be_changed(base_url, tmp_path, name):
    outside = tmp_path / "fuera.json"
    outside.write_text("{}")
    status, body = call(f"{base_url}/api/songs/apply", {"song": name, "report": {}, "changes": [1]})
    assert status == 400
    assert "No encuentro la ficha" in body["detail"]
    assert outside.read_text() == "{}"


@pytest.mark.parametrize(
    "data",
    [[], {}, {"song": "loser", "report": 1, "changes": [1]}]
    + [{"song": "loser", "report": {}, "changes": c} for c in (None, "1", [1.5], [True], ["1"])],
)
def test_malformed_orders_are_400(base_url, data):
    status, body = call(f"{base_url}/api/songs/apply", data)
    assert status == 400
    assert "No se entendió" in body["detail"]


@pytest.mark.parametrize(
    "headers", [{"Origin": "https://example.com"}, {"Origin": "null"}, {"Host": "example.com:80"}]
)
def test_other_websites_cannot_use_the_sheets(base_url, headers):
    assert call(f"{base_url}/api/songs", headers=headers)[0] == 403
    assert call(f"{base_url}/api/songs/apply", {"song": "loser"}, headers)[0] == 403
    assert call(f"{base_url}/api/songs", headers={"Origin": base_url})[0] == 200


def test_other_websites_cannot_compare(base_url):
    assert call(f"{base_url}/api/compare", {}, {"Origin": "https://example.com"})[0] == 403
