import pytest

from tonematch.songs.model import pitch_class, read_song, tuning_name


def errors(data):
    song, found = read_song(data)
    assert (song is None) == bool(found)
    return {i.path: i.message for i in found}


def test_minimum_sheet_is_valid(sheet):
    song, found = read_song(sheet)
    assert found == []
    assert song.patches[0].chain == ()


def test_missing_field(sheet):
    del sheet["artist"]
    assert errors(sheet) == {"artist": "campo obligatorio"}


def test_no_patches(sheet):
    sheet["patches"] = []
    assert list(errors(sheet)) == ["patches"]


def test_error_inside_the_chain_names_its_position(sheet):
    block = {"block": "Room", "params": {}}
    sheet["patches"][0]["chain"] = [block, block, {"block": "Room"}]
    assert errors(sheet) == {"patches[0].chain[2].params": "campo obligatorio"}


def test_several_errors_are_reported_at_once(sheet):
    del sheet["title"]
    sheet["patches"][0]["amp"]["channel"] = "Crunch"
    assert set(errors(sheet)) == {"title", "patches[0].amp.channel"}


def test_unknown_field_is_error(sheet):
    sheet["lyrics"] = "la la la"
    sheet["patches"][0]["amp"]["photo"] = "x"
    sheet["patches"][0]["tab"] = "x"
    assert errors(sheet) == {
        "lyrics": "campo no admitido",
        "patches[0].amp.photo": "campo no admitido",
        "patches[0].tab": "campo no admitido",
    }


def test_each_patch_has_its_own_amp(sheet):
    second = {**sheet["patches"][0], "id": "p2"}
    second["amp"] = {**second["amp"], "channel": "Drive"}
    sheet["patches"].append(second)
    song, _ = read_song(sheet)
    assert [p.amp.channel for p in song.patches] == ["Clean", "Drive"]


def test_repeated_patch_id(sheet):
    sheet["patches"] *= 2
    assert errors(sheet) == {"patches[1].id": "'p1' está repetido"}


@pytest.mark.parametrize("data", [None, [], "x", 3])
def test_root_must_be_an_object(data):
    assert list(errors(data)) == ["(raíz)"]


@pytest.mark.parametrize(
    ("field", "value", "path"),
    [
        ("song_version", "2.0", "song_version"),
        ("title", "  ", "title"),
        ("tuning", list("EADGB"), "tuning"),
        ("tuning", list("EADGBH"), "tuning[5]"),
        ("tuning", "EADGBE", "tuning"),
        ("tempo", [{"from_measure": 1, "bpm": 0}], "tempo[0].bpm"),
        ("tempo", [{"from_measure": 1, "bpm": float("nan")}], "tempo[0].bpm"),
        ("tempo", [{"from_measure": 1, "bpm": 10**400}], "tempo[0].bpm"),
        ("tempo", [{"from_measure": 5, "bpm": 9}] * 2, "tempo[1].from_measure"),
        ("sources", [{"url": "C:/tab.gp5"}], "sources[0].url"),
        ("status", {"patch_saved": "yes"}, "status.patch_saved"),
        ("patches", {}, "patches"),
    ],
)
def test_wrong_values(sheet, field, value, path):
    assert path in errors({**sheet, field: value})


@pytest.mark.parametrize(
    ("field", "value", "path"),
    [
        ("slot", 100, "slot"),
        ("slot", True, "slot"),
        ("slot", 5.0, "slot"),
        ("chain", [{"block": "Room", "params": {"Mix": None}}], "chain[0].params.Mix"),
        ("lint_ignore", [{"rule": "all", "reason": "x"}], "lint_ignore[0].rule"),
    ],
)
def test_wrong_patch_values(sheet, field, value, path):
    sheet["patches"][0][field] = value
    assert f"patches[0].{path}" in errors(sheet)


def test_lint_ignore_requires_reason(sheet):
    sheet["patches"][0]["lint_ignore"] = [{"rule": "L-01"}]
    assert errors(sheet) == {"patches[0].lint_ignore[0].reason": "campo obligatorio"}


def test_flats_and_sharps_are_equivalent():
    flats, sharps = ["Eb", "Ab", "Db", "Gb", "Bb", "Eb"], ["D#", "G#", "C#", "F#", "A#", "D#"]
    assert tuning_name(tuple(flats)) == tuning_name(tuple(sharps)) == "medio tono abajo"


@pytest.mark.parametrize(
    ("notes", "name"),
    [("E A D G B E", "estándar"), ("D A D G B E", "drop D"), ("D A D G A D", "D A D G A D")],
)
def test_tuning_name(notes, name):
    assert tuning_name(tuple(notes.split())) == name


def test_pitch_class_wraps_around():
    assert (pitch_class("Cb"), pitch_class("B#"), pitch_class("H")) == (11, 0, None)
