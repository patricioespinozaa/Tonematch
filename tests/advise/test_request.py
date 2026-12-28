import json

import pytest

from tonematch.advise.request import (
    EVIDENCE,
    REPLY_SCHEMA,
    SUPPORTED_REPORTS,
    AdviceError,
    NothingToPlan,
    build_request,
)
from tonematch.report import REPORT_VERSION
from tonematch.service import validate_song


def test_current_report_version_is_supported():
    assert REPORT_VERSION in SUPPORTED_REPORTS


def test_only_picked_fields_are_sent(report, song, catalog):
    request = build_request(report, catalog, song)
    sent = request.system + request.data
    for private in ("privado", "secreta", "ficha-privada", "ampli de Ana", "duration_s"):
        assert private not in sent
    data = json.loads(request.data)
    assert set(data) == {"report", "patch", "song"}
    assert data["report"]["suggestions"] == report["suggestions"]
    assert data["song"]["section"]["amp"]["controls"] == {"Gain": 3, "Bass": 5}


def test_files_named_in_the_notes_are_hidden(report, catalog):
    names = ["demo.mp3", "mi demo.mp3", "Año (toma 2), final.wav"]
    report["sources"] = {"mine": r"C:\Ana\yo.wav", "reference": [f"/home/ana/{n}" for n in names]}
    report["notes"] = [f"La guitarra de {', '.join(names)} se separó de la mezcla."]
    report["warnings"] = ["Revisa yo.wav y /home/ana/demo.mp3. Sube Bass."]
    sent = json.loads(build_request(report, catalog).data)["report"]
    hidden = "(archivo), (archivo), (archivo)"
    assert sent["notes"] == [f"La guitarra de {hidden} se separó de la mezcla."]
    assert sent["warnings"] == ["Revisa (archivo) y (archivo). Sube Bass."]


@pytest.mark.parametrize(
    ("path", "name"),
    [("/m/AC\\DC demo.mp3", "AC\\DC demo.mp3"), ("/m/demo.mp3/", "demo.mp3")],
)
def test_unusual_paths_are_hidden_whole(report, catalog, path, name):
    report["sources"]["reference"] = [path]
    report["notes"] = [f"La guitarra de {name} se separó de la mezcla."]
    assert json.loads(build_request(report, catalog).data)["report"]["notes"] == [
        "La guitarra de (archivo) se separó de la mezcla."
    ]


def test_a_short_file_name_does_not_break_the_words(report, catalog):
    report["sources"]["mine"] = "a"
    report["notes"] = ["Baja a la mitad."]
    assert json.loads(build_request(report, catalog).data)["report"]["notes"] == [
        "Baja (archivo) la mitad."
    ]


def test_prompt_carries_the_whole_catalog_and_is_stable(report, song, catalog):
    first, second = build_request(report, catalog), build_request(report, catalog, song)
    assert first.system == second.system
    assert all(f"\n{name} [" in first.system for name in catalog.effects)


def test_reported_patch_wins_over_the_sheet(report, song, catalog):
    request = build_request(report, catalog, song)
    assert request.patch[0].values["SUSTN"] == 70
    assert not request.patch_from_sheet


def test_sheet_is_the_starting_point_without_a_patch(report, song, catalog):
    report["device"]["patch"] = None
    request = build_request(report, catalog, song)
    assert request.patch[0].values == {"SUSTN": 40}
    assert request.patch_from_sheet


def test_patch_or_sheet_is_required(report, catalog):
    report["device"]["patch"] = None
    with pytest.raises(AdviceError, match="qué bloques tiene tu pedal"):
        build_request(report, catalog)


def test_sheet_with_unknown_block_is_not_a_starting_point(report, sheet, catalog):
    report["device"]["patch"] = None
    sheet["patches"][0]["chain"] = [{"block": "NYC Muf", "params": {}}]
    with pytest.raises(AdviceError, match="¿Quisiste decir NYC Muff?"):
        build_request(report, catalog, validate_song(sheet).song)


def test_sheet_with_several_patches_needs_a_choice(report, sheet, catalog):
    sheet["patches"].append(sheet["patches"][0] | {"id": "intro", "name": "Intro"})
    song = validate_song(sheet).song
    with pytest.raises(AdviceError, match="riff, intro"):
        build_request(report, catalog, song)
    with pytest.raises(AdviceError, match="no tiene el patch 'solo'"):
        build_request(report, catalog, song, "solo")
    assert build_request(report, catalog, song, "intro").section.name == "Intro"


@pytest.mark.parametrize("bad", [[], {}, {"report_version": "0.1"}, None])
def test_other_files_are_rejected(bad, catalog):
    with pytest.raises(AdviceError, match="No es un informe"):
        build_request(bad, catalog)


@pytest.mark.parametrize("key", ["device", "suggestions", "summary"])
def test_damaged_report_is_rejected(report, key, catalog):
    del report[key]
    with pytest.raises(AdviceError, match="incompleto"):
        build_request(report, catalog)


def test_schema_is_closed_and_covers_every_suggestion():
    def objects(node):
        if isinstance(node, dict):
            if node.get("type") == "object":
                yield node
            for value in node.values():
                yield from objects(value)

    for node in objects(REPLY_SCHEMA):
        assert node["additionalProperties"] is False
        assert node["required"] == list(node["properties"])
    from tonematch.recommend.device import PEDAL_NAME

    assert {*PEDAL_NAME, "compressor", "graphic_eq", "reverb", "delay", "modulation"} < {*EVIDENCE}


def test_nothing_to_plan_comes_before_the_missing_patch(report, catalog):
    report["device"]["patch"], report["suggestions"] = None, []
    with pytest.raises(NothingToPlan):
        build_request(report, catalog)


def test_sheet_with_too_many_blocks_is_not_a_starting_point(report, sheet, catalog):
    report["device"]["patch"] = None
    sheet["patches"][0]["chain"] = [{"block": "ZNR", "params": {}}] * 6
    with pytest.raises(AdviceError, match="Tiene 6 bloques y Zoom G1X Four admite 5"):
        build_request(report, catalog, validate_song(sheet).song)


def test_control_characters_of_a_sheet_are_escaped(report, sheet, catalog):
    note = "a\x9b31m\u202eb"
    sheet["technique"] = [note]
    data = build_request(report, catalog, validate_song(sheet).song).data
    assert all(c.isprintable() or c == "\n" for c in data)
    assert json.loads(data)["song"]["technique"] == [note]


def test_errors_of_the_report_are_escaped(report, catalog):
    report["device"]["patch"] = [{"block": "X\x1b[2J", "params": {}}]
    with pytest.raises(AdviceError) as error:
        build_request(report, catalog)
    assert str(error.value).isprintable()
    report["report_version"] = "\x1b[2J"
    with pytest.raises(AdviceError) as error:
        build_request(report, catalog)
    assert str(error.value).isprintable()
