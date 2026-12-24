"""Song sheets over HTTP (F0013, F0015): real server with its own sheets folder."""

import json
import shutil
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from tests.conftest import chord_like
from tests.web.test_server import _post, _wav
from tonematch.songs.io import create_sheet, read_sheet, save_sheet
from tonematch.web.server import make_server
from tonematch.web.songs import songs_payload

EXAMPLES = Path(__file__).parents[2] / "examples" / "songs"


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


def test_list_says_tuning_folder_and_version(base_url, folder):
    data = call(f"{base_url}/api/songs")[1]
    assert data["folder"] == str(folder)
    [song] = data["songs"]
    assert song["tuning"] == "estándar"
    before = song["version"]
    sheet = read_sheet(folder / "loser.json")
    sheet["artist"] = "Otro"
    save_sheet(folder / "loser.json", sheet)
    assert call(f"{base_url}/api/songs")[1]["songs"][0]["version"] != before


def test_folder_in_the_home_is_shown_with_a_tilde(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert songs_payload(tmp_path / ".tonematch" / "songs")["folder"] == "~/.tonematch/songs"


def test_sheet_has_the_setup_of_each_patch(base_url, folder):
    shutil.copy(EXAMPLES / "call-me-little-sunshine.json", folder)
    status, data = call(f"{base_url}/api/songs/sheet?name=call-me-little-sunshine")
    assert status == 200
    song = data["song"]
    assert song["tuning"] == {"name": "un tono abajo", "notes": "D G C F A D"}
    riff = song["patches"][1]
    assert [b["block"] for b in riff["chain"]] == ["MS 800", "ZNR", "Room"]
    assert [b["role"] for b in riff["chain"]] == ["simulador de ampli", "puerta de ruido", "reverb"]
    assert riff["amp"]["controls"][0] == {"name": "Gain", "value": 3}
    # Only a number from 0 to 100 gets a bar: Input is a text and PreD goes from 1 to 200.
    params = {p["name"]: p["percent"] for p in riff["chain"][0]["params"]}
    assert (params["Input"], params["Gain"]) == (None, 60)
    assert riff["chain"][2]["params"][0] == {"name": "PreD", "value": 5, "percent": None}
    assert data["issues"] == []


def test_sheet_brings_the_warnings_of_its_patch(base_url, folder):
    sheet = read_sheet(folder / "loser.json")
    sheet["patches"][0]["amp"]["channel"] = "Drive"
    sheet["patches"][0]["chain"] = [
        {"block": "MS 800", "params": {}},
        {"block": "Raro", "params": {}},
    ]
    save_sheet(folder / "loser.json", sheet)
    data = call(f"{base_url}/api/songs/sheet?name=loser")[1]
    assert [(i["level"], i["rule"], i["patch"]) for i in data["issues"]] == [
        ("warning", "L-01", 0),
        ("info", None, 0),
    ]
    assert data["song"]["patches"][0]["chain"][1]["role"] is None


@pytest.mark.parametrize("text", ["{}", '{"title": ', "[1]"])
def test_broken_sheet_brings_its_text_and_errors(base_url, folder, text):
    (folder / "mi ficha.json").write_text(text)
    status, data = call(f"{base_url}/api/songs/sheet?name=mi%20ficha")
    assert status == 200
    assert data["song"] is None
    assert data["text"] == text
    assert all(i["level"] == "error" for i in data["issues"])
    assert data["issues"]


def test_new_song(base_url, folder):
    order = {"title": "R U Mine?", "artist": "Arctic Monkeys"}
    assert call(f"{base_url}/api/songs/new", order) == (200, {"name": "r-u-mine"})
    sheet = read_sheet(folder / "r-u-mine.json")
    assert (sheet["title"], sheet["artist"]) == ("R U Mine?", "Arctic Monkeys")
    status, body = call(f"{base_url}/api/songs/new", order)
    assert status == 400
    assert "Ya existe una ficha r-u-mine" in body["detail"]

    order["artist"] = "Otra banda"
    assert call(f"{base_url}/api/songs/new", order)[1] == {"name": "r-u-mine-otra-banda"}
    assert read_sheet(folder / "r-u-mine.json") == sheet


def test_same_title_by_artists_that_do_not_change_the_name(base_url, folder):
    names = [
        call(f"{base_url}/api/songs/new", {"title": "Loser", "artist": artist})[1].get("name")
        for artist in ("Кино", "夜に", "кино")
    ]
    assert names == ["loser-2", "loser-3", None]
    long = [
        call(f"{base_url}/api/songs/new", {"title": "a" * 80, "artist": artist})[1]["name"]
        for artist in ("Uno", "Dos")
    ]
    assert long == ["a" * 60, "a" * 60 + "-dos"]


def test_another_song_of_the_same_artist_does_not_block_the_name(base_url, folder):
    names = [
        call(f"{base_url}/api/songs/new", {"title": title, "artist": "Кино"})[1].get("name")
        for title in ("Loser 2", "Loser", "Песня 1", "Кино 1", "loser")
    ]
    assert names == ["loser-2", "loser-3", "1", "1-2", None]


def test_text_that_cannot_be_saved_leaves_no_file(base_url, folder):
    status, body = call(f"{base_url}/api/songs/new", {"title": "X\ud83c", "artist": "A"})
    assert status == 400
    assert "no se puede guardar" in body["detail"]
    assert not (folder / "x.json").exists()


@pytest.mark.parametrize(
    "order",
    [{"title": " ", "artist": "A"}, {"title": "A", "artist": ""}, {"title": "?", "artist": "A"}],
)
def test_new_song_needs_a_title_and_an_artist(base_url, folder, order):
    assert call(f"{base_url}/api/songs/new", order)[0] == 400
    assert [p.name for p in folder.glob("*.json")] == ["loser.json"]


def _open(base_url, name="loser"):
    return call(f"{base_url}/api/songs/sheet?name={name}")[1]


def test_save_an_edit(base_url, folder):
    opened = _open(base_url)
    before = (folder / "loser.json").read_bytes()
    text = opened["text"].replace('"Sustain": 40', '"Sustain": 65')
    order = {"name": "loser", "version": opened["version"], "text": text}
    status, data = call(f"{base_url}/api/songs/save", order)
    assert (status, data["saved"]) == (200, True)
    assert data["song"]["patches"][0]["chain"][0]["params"][0]["value"] == 65
    assert data["version"] == _open(base_url)["version"] != opened["version"]
    assert (folder / "loser.json.bak").read_bytes() == before


@pytest.mark.parametrize(
    ("old", "new", "error"),
    [
        ('"artist"', '"artista"', "artist"),
        ("{", "", "(archivo)"),
        ('"title": "Loser"', '"title": "\\ud83c"', "(archivo)"),
    ],
)
def test_an_edit_with_errors_is_not_saved(base_url, folder, old, new, error):
    opened = _open(base_url)
    before = (folder / "loser.json").read_bytes()
    text = opened["text"].replace(old, new, 1)
    assert text != opened["text"]
    order = {"name": "loser", "version": opened["version"], "text": text}
    status, data = call(f"{base_url}/api/songs/save", order)
    assert (status, data["saved"]) == (200, False)
    assert error in [i["path"] for i in data["issues"]]
    assert (folder / "loser.json").read_bytes() == before


def test_an_edit_does_not_overwrite_a_newer_sheet(base_url, folder):
    opened = _open(base_url)
    sheet = read_sheet(folder / "loser.json")
    sheet["artist"] = "Cambiado"
    save_sheet(folder / "loser.json", sheet)
    order = {"name": "loser", "version": opened["version"], "text": opened["text"]}
    status, body = call(f"{base_url}/api/songs/save", order)
    assert status == 400
    assert "cambió en el disco" in body["detail"]
    assert read_sheet(folder / "loser.json")["artist"] == "Cambiado"


def test_edits_name_a_sheet_of_the_folder(base_url, tmp_path):
    outside = tmp_path / "fuera.json"
    outside.write_text("{}")
    assert call(f"{base_url}/api/songs/sheet?name=../fuera")[0] == 400
    assert call(f"{base_url}/api/songs/sheet")[0] == 400
    order = {"name": "../fuera", "version": "", "text": "{}"}
    status, body = call(f"{base_url}/api/songs/save", order)
    assert status == 400
    assert "No encuentro la ficha" in body["detail"]
    assert outside.read_text() == "{}"


@pytest.mark.parametrize("path", ["new", "save"])
@pytest.mark.parametrize("data", [[], {}, {"title": 1, "artist": "A"}, {"name": "loser"}, b"\xff"])
def test_malformed_edits_are_400(base_url, path, data):
    status, body = call(f"{base_url}/api/songs/{path}", data)
    assert status == 400
    assert "No se entendió" in body["detail"]


def test_other_websites_cannot_read_or_edit(base_url):
    headers = {"Origin": "https://example.com"}
    assert call(f"{base_url}/api/songs/sheet?name=loser", headers=headers)[0] == 403
    for path in ("new", "save"):
        assert call(f"{base_url}/api/songs/{path}", {"title": "A"}, headers)[0] == 403
