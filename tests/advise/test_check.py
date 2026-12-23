import pytest

from tests.advise.conftest import reply, step
from tonematch.advise.check import check_reply
from tonematch.advise.request import AdviceError, build_request


@pytest.fixture
def check(request_, catalog):
    return lambda *steps: check_reply(reply(*steps), request_, catalog)


def reason(advice):
    assert advice.steps == ()
    return advice.discarded[0].reason


def test_valid_step_knows_the_starting_value(check):
    advice = check(step(settings={"Sustain": "85"}))
    setting = advice.steps[0].settings[0]
    assert (setting.param, setting.start, setting.value) == ("Sustain", 70, 85)
    assert advice.chain[0].values["SUSTN"] == 85
    assert advice.discarded == ()


def test_original_patch_is_not_changed(check, request_):
    check(step(settings={"Sustain": "85"}))
    assert request_.patch[0].values["SUSTN"] == 70


@pytest.mark.parametrize(
    ("bad", "expected"),
    [
        (step(block="Inventado"), "no está en el catálogo"),
        (step(block=None), "no está en el catálogo"),
        (step(settings={"Brillo": "3"}), "no tiene el parámetro"),
        (step(settings={"Sustain": "140"}), "no es válido"),
        (step(block="Hall", settings={"Mix": "20"}), "no está en tu patch"),
        (step("remove", "Hall"), "no está en tu patch"),
        (step("add", "Hall", after="Room"), "Room no está en tu patch"),
        (step(settings={"Sustain": "50"}), "al revés de lo que se midió"),
        (step(settings={"Sustain": "70"}), "no cambia nada"),
        (step(settings={"Sustain": "85"}, based_on=[]), "no se apoya"),
        (step(settings={"Sustain": "85"}, based_on=["bass", "song"]), "no se apoya"),
        (step("amp", None, {"Bass": "6"}), "indícalas en una ficha"),
    ],
)
def test_unusable_steps_are_discarded(check, bad, expected):
    assert expected in reason(check(bad))


def test_discarded_step_changes_nothing_and_the_rest_continue(check):
    advice = check(step(settings={"Tone": "60", "Sustain": "50"}), step(settings={"Sustain": "80"}))
    assert advice.chain[0].values == {"SUSTN": 80, "Tone": 58}
    assert advice.discarded[0].step == "Cambiar NYC Muff (Tone 60, Sustain 50)"


def test_add_and_remove_follow_the_order_and_the_limit(report, catalog):
    names = ["NYC Muff", "ZNR", "Room", "Comp", "Tremolo"]
    report["device"]["patch"] = [{"block": n, "params": {}} for n in names]
    request = build_request(report, catalog)
    add = step("add", "Hall", after="znr", based_on=["reverb"])
    advice = check_reply(reply(add), request, catalog)
    assert "ya usa los 5 bloques" in reason(advice)
    advice = check_reply(reply(step("remove", "Room"), add), request, catalog)
    assert [b.effect.name for b in advice.chain] == ["NYC Muff", "ZNR", "Hall", "Comp", "Tremolo"]


def test_inverted_controls_are_compared_the_right_way(report, catalog):
    found = [
        (e, c, k)
        for e in catalog.effects.values()
        for k, c in e.controls.items()
        if c.invert and k == "middle"
    ]
    effect, control, _ = found[0]
    low, high = effect.param(control.param).range
    report["device"]["patch"] = [
        {"block": effect.name, "params": {control.param: (low + high) // 2}}
    ]
    report["suggestions"] = [{"control_id": "middle", "action": "subir"}]
    request = build_request(report, catalog)

    def move(value):
        raw = step(block=effect.name, settings={control.param: f"{value:g}"}, based_on=["middle"])
        return check_reply(reply(raw), request, catalog)

    assert move(low).steps
    assert "al revés" in reason(move(high))


def test_amp_knobs_come_from_the_sheet(report, song, catalog):
    request = build_request(report, catalog, song)

    def move(**knobs):
        raw = step("amp", None, knobs, based_on=["song"])
        return check_reply(reply(raw), request, catalog)

    setting = move(gain="4,5").steps[0].settings[0]
    assert (setting.param, setting.start, setting.value) == ("Gain", 3, 4.5)
    assert "al revés" in reason(move(Gain="2"))
    assert "no tiene la perilla 'Presence'" in reason(move(Presence="2"))
    assert "no es un valor" in reason(move(Bass="nan"))
    assert "no es un valor" in reason(move(Bass="mucho"))
    assert "no cambia nada" in reason(move(Bass="5"))


def test_value_by_ear_is_accepted(check):
    advice = check(step("add", "Hall", {"Decay": None}, after="ZNR", based_on=["reverb"]))
    assert advice.steps[0].settings[0].value is None
    assert advice.chain[2].values == {}


def test_result_is_checked_with_the_sheet_rules(check):
    advice = check(step("add", "Hall", after=None, based_on=["reverb"]))
    assert any("le corta la cola" in w for w in advice.warnings)


def test_control_characters_are_removed(request_, catalog):
    data = reply(step(settings={"Sustain": "85"}, why="Suena\x1b[31m\nmás")) | {"summary": "a\x07b"}
    advice = check_reply(data, request_, catalog)
    assert advice.steps[0].why == "Suena [31m más"
    assert advice.summary == "a b"


@pytest.mark.parametrize(
    "bad",
    [None, [], {}, reply() | {"summary": 3}, reply("x"), reply({}), reply(step(based_on=None))],
)
def test_wrong_shape_is_an_error(bad, request_, catalog):
    with pytest.raises(AdviceError, match="forma esperada"):
        check_reply(bad, request_, catalog)
