import pytest

from tonematch.catalog.loader import load_catalog
from tonematch.catalog.patch import PatchError
from tonematch.songs.apply import ApplyError, apply_changes, pick_patch, set_amp, to_patch
from tonematch.songs.model import read_song

CATALOG = load_catalog()


@pytest.fixture
def muff(sheet):
    """Sheet with a fuzz (parameters named as in ToneLib) and a gate."""
    sheet["patches"][0]["chain"] = [
        {"block": "nyc muff", "params": {"Sustain": 70, "Tone": 90}},
        {"block": "ZNR", "params": {"Detect": "GTRIN"}},
    ]
    return sheet


def report(data, *devices, patch="p1"):
    """Report of a comparison that started from the sheet, with these `device` targets."""
    song = read_song(data)[0]
    return {
        "song": {"title": song.title, "artist": song.artist, "patch": patch},
        "device": {
            "patch": [b.to_dict() for b in to_patch(pick_patch(song, patch), CATALOG)],
        },
        "suggestions": [{"device": d} for d in devices],
    }


def move(param, start, to, block="NYC Muff"):
    change = {"param": param, "from": start, "to": to, "range": [0, 100]}
    return {"status": "in_patch", "block": block, "changes": [change], "text": "mover"}


def apply(data, rep, *numbers):
    return apply_changes(data, read_song(data)[0], rep, list(numbers), CATALOG)


def params(data):
    return data["patches"][0]["chain"][0]["params"]


def test_to_patch_uses_catalog_names(muff):
    first, gate = to_patch(read_song(muff)[0].patches[0], CATALOG)
    assert (first.effect.name, first.values) == ("NYC Muff", {"SUSTN": 70, "Tone": 90})
    assert gate.values == {"DETCT": "GTRIN"}


@pytest.mark.parametrize(
    "block",
    [
        {"block": "Futuro", "params": {}},
        {"block": "ZNR", "params": {"Nada": 1}},
        {"block": "ZNR", "params": {"Depth": 101}},
        {"block": "NYC Muff", "params": {"Sustain": 70, "SUSTN": 70}},
    ],
)
def test_to_patch_rejects_what_the_pedal_cannot_have(sheet, block):
    sheet["patches"][0]["chain"] = [block]
    with pytest.raises(PatchError, match="Patch 'p1' de la ficha"):
        to_patch(read_song(sheet)[0].patches[0], CATALOG)


def test_to_patch_rejects_too_many_blocks(sheet):
    sheet["patches"][0]["chain"] = [{"block": "Comp", "params": {}}] * 6
    with pytest.raises(PatchError, match="6 bloques"):
        to_patch(read_song(sheet)[0].patches[0], CATALOG)


def test_pick_patch(sheet):
    song = read_song(sheet)[0]
    assert pick_patch(song, None).id == "p1"
    with pytest.raises(ApplyError, match="Tiene: p1"):
        pick_patch(song, "otro")
    sheet["patches"].append({**sheet["patches"][0], "id": "p2"})
    with pytest.raises(ApplyError, match="Elige uno: p1, p2"):
        pick_patch(read_song(sheet)[0], None)


def test_only_the_chosen_changes_are_saved(muff):
    result = apply(muff, report(muff, move("SUSTN", 70, 90), move("Tone", 90, 60)), 1)
    assert params(result.data) == {"Sustain": 90, "Tone": 90}
    assert result.saved == ["NYC Muff · Sustain: 70 → 90"]
    assert params(muff)["Sustain"] == 70  # the original is not touched


def test_two_changes_of_the_same_parameter(muff):
    rep = report(muff, move("SUSTN", 70, 90), move("SUSTN", 90, 95))
    assert params(apply(muff, rep, 1, 2).data)["Sustain"] == 95
    # Without the first change, the second one starts from the value of the sheet.
    assert params(apply(muff, rep, 2).data)["Sustain"] == 75


def test_saving_twice_does_not_move_twice(muff):
    rep = report(muff, move("SUSTN", 70, 90))
    once = apply(muff, rep, 1).data
    again = apply(once, rep, 1)
    assert again.saved == []
    assert "ya no vale 70" in again.skipped[0]
    assert params(again.data)["Sustain"] == 90


def test_numbers_written_as_text_count_as_the_same_value(muff):
    params(muff)["Sustain"] = "70"
    result = apply(muff, report(muff, move("SUSTN", 70, 90)), 1)
    assert params(result.data)["Sustain"] == 90


def test_what_cannot_be_saved_is_left_by_hand(muff):
    unknown = {**move("VOL", None, None)}
    amp = {"status": "not_in_patch", "block": None, "changes": [], "text": "muévelo en tu ampli"}
    result = apply(muff, report(muff, unknown, amp), 1, 2)
    assert result.saved == []
    assert result.data == muff
    assert "Cambio 2, a mano: muévelo en tu ampli" in result.skipped


def test_repeated_block_is_left_by_hand(muff):
    muff["patches"][0]["chain"].append({"block": "NYC Muff", "params": {"Sustain": 10}})
    result = apply(muff, report(muff, move("SUSTN", 70, 90)), 1)
    assert result.saved == []
    assert "más de una vez" in result.skipped[0]


def test_reports_of_something_else_are_rejected(muff):
    rep = report(muff, move("SUSTN", 70, 90))
    with pytest.raises(ApplyError, match="no se hizo desde una ficha"):
        apply(muff, {**rep, "song": None}, 1)
    with pytest.raises(ApplyError, match="es de Otra"):
        apply(muff, {**rep, "song": {**rep["song"], "title": "Otra"}}, 1)
    with pytest.raises(ApplyError, match="no tiene el cambio 2"):
        apply(muff, rep, 2)
    with pytest.raises(ApplyError, match="no tiene el cambio 0"):
        apply(muff, rep, 0)
    muff["patches"][0]["chain"].pop()
    with pytest.raises(ApplyError, match="La cadena de la ficha cambió"):
        apply(muff, rep, 1)


def test_set_amp(sheet):
    song = read_song(sheet)[0]
    result = set_amp(sheet, song, None, {"gain": 4.5})
    assert result.data["patches"][0]["amp"]["controls"] == {"Gain": 4.5}
    assert result.saved == ["Ampli · Gain: 3 → 4,5"]
    with pytest.raises(ApplyError, match="Tiene: Gain"):
        set_amp(sheet, song, None, {"Bass": 1})


def test_values_that_do_not_change_are_not_saved(muff):
    result = apply(muff, report(muff, move("SUSTN", 70, 70)), 1)
    assert (result.saved, result.skipped) == ([], ["Cambio 1: NYC Muff · Sustain ya está en 70."])
    knobs = set_amp(muff, read_song(muff)[0], None, {"Gain": 3})
    assert (knobs.saved, knobs.skipped) == ([], ["Ampli · Gain ya está en 3."])


def test_sheet_edited_with_a_wrong_value_is_explained(muff):
    rep = report(muff, move("SUSTN", 70, 90))
    params(muff)["Sustain"] = 700
    with pytest.raises(ApplyError, match="Sustain"):
        apply(muff, rep, 1)
