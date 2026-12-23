from tests.advise.conftest import reply, step
from tonematch.advise.check import check_reply
from tonematch.advise.client import Reply
from tonematch.advise.render import patch_text, render_advice, render_preview
from tonematch.advise.request import build_request
from tonematch.catalog.patch import parse_patch

REPLY = Reply(None, "claude-opus-5-6", 123, 50)


def test_plan_shows_steps_result_and_discarded(request_, catalog):
    data = reply(
        step(settings={"Sustain": "85", "Balance": "90"}),
        step("add", "Hall", {"Mix": "20", "Decay": None}, after="ZNR", based_on=["reverb"]),
        step("remove", "Room"),
    )
    text = render_advice(check_reply(data, request_, catalog), request_, REPLY)
    assert "1. **NYC Muff** · Sustain: 70 → 85, Balance: 90 (no sé en cuánto está ahora)" in text
    assert "2. **Agrega Hall después de ZNR** · Mix: 20, Decay: de oído" in text
    assert (
        "    NYC Muff: Sustain=85, Tone=58, Balance=90 > ZNR: Detect=GTRIN > Hall: Mix=20" in text
    )
    assert "- Quitar Room: Room no está en tu patch" in text
    assert "- Cuidado." in text
    assert "123 tokens de entrada" in text


def test_resulting_patch_can_be_pasted_in_compare(request_, catalog):
    assert parse_patch(patch_text(request_.patch), catalog) == request_.patch


def test_replaced_and_moved_blocks(request_, catalog):
    data = reply(
        step("move", "ZNR"),
        step("replace", "NYC Muff", {"Gain": "90"}, new_block="TS Drive"),
    )
    text = render_advice(check_reply(data, request_, catalog), request_, REPLY)
    assert "1. **Mueve ZNR al inicio de la cadena**" in text
    assert "2. **Cambia NYC Muff por TS Drive** · Gain: 90" in text


def test_plan_without_steps_points_to_the_report(request_, catalog):
    text = render_advice(check_reply(reply(), request_, catalog), request_, REPLY)
    assert "Usa las sugerencias del informe" in text
    assert "quedaría así" not in text


def test_assumed_patch_is_said(report, song, catalog):
    report["device"]["patch"] = None
    request = build_request(report, catalog, song)
    amp = step("amp", None, {"Bass": "6"}, based_on=["song"])
    text = render_advice(check_reply(reply(amp), request, catalog), request, REPLY)
    assert "supuse que grabaste con el de la ficha" in text
    assert "1. **Tu ampli** · Bass: 5 → 6" in text


def test_preview_shows_the_data_in_full(request_):
    text = render_preview(request_)
    assert request_.data in text
    assert "No se envió nada" in text


def test_control_characters_of_a_sheet_are_not_printed(report, catalog):
    sense = {"FREQ": 50, "Sense": "\x1b[2J"}
    report["device"]["patch"] = [{"block": "LowPassFL", "params": sense}]
    request = build_request(report, catalog)
    move = step(block="LowPassFL", settings={"FREQ": "60"})
    text = render_advice(check_reply(reply(move), request, catalog), request, REPLY)
    assert "Sense=\\u001b[2J" in text
    assert "\x1b" not in text
