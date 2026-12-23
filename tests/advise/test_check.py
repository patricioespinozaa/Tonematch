import pytest

from tests.advise.conftest import reply, step
from tonematch.advise.check import check_reply
from tonematch.advise.request import AdviceError, build_request
from tonematch.service import validate_song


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
    advice = check_reply(reply(step("remove", "Tremolo"), add), request, catalog)
    assert [b.effect.name for b in advice.chain] == ["NYC Muff", "ZNR", "Hall", "Room", "Comp"]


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


@pytest.fixture
def plan(report, catalog):
    """Check a reply against a patch and suggestions given as `{control_id: action}`."""

    def run(blocks, suggestions, *steps):
        report["device"]["patch"] = [{"block": n, "params": p} for n, p in blocks]
        report["suggestions"] = [{"control_id": c, "action": a} for c, a in suggestions.items()]
        return check_reply(reply(*steps), build_request(report, catalog), catalog)

    return run


def test_block_to_raise_cannot_be_removed(plan):
    blocks = [("NYC Muff", {"SUSTN": 70}), ("ZNR", {})]
    advice = plan(blocks, {"gain": "subir"}, step("remove", "NYC Muff"))
    assert "quita un bloque" in reason(advice)
    assert plan(blocks, {"gain": "subir"}, step("remove", "ZNR")).steps


def test_block_added_back_keeps_its_values_and_direction(plan):
    blocks = [("NYC Muff", {"SUSTN": 70, "Tone": 58}), ("ZNR", {})]
    remove = step("remove", "NYC Muff")
    lower = plan(blocks, {"gain": "bajar"}, remove, step("add", "NYC Muff", after="ZNR"))
    assert lower.chain[1].values == {"SUSTN": 70, "Tone": 58}
    higher = plan(blocks, {"gain": "bajar"}, remove, step("add", "NYC Muff", {"Sustain": "90"}))
    assert "al revés" in higher.discarded[0].reason


def test_adding_what_should_be_lowered(plan):
    add = step("add", "Hall", after="Room", based_on=["reverb"])
    assert "agrega un bloque" in reason(plan([("Room", {})], {"reverb": "bajar"}, add))
    swap = plan(
        [("Room", {})],
        {"reverb": "bajar"},
        step("remove", "Room", based_on=["reverb"]),
        add | {"after": None},
    )
    assert len(swap.steps) == 2


def test_values_that_the_catalog_only_describes_are_not_accepted(plan):
    advice = plan(
        [("LowPassFL", {})],
        {"treble": "bajar"},
        step(block="LowPassFL", settings={"Sense": "banana, x > y"}, based_on=["treble"]),
    )
    assert "no sé qué valores admite" in reason(advice)


def test_off_is_the_lowest_gain(plan):
    off = step(block="MS 1959", settings={"Input1": "OFF"})
    assert "al revés" in reason(plan([("MS 1959", {"Input1": 60})], {"gain": "subir"}, off))
    assert plan([("MS 1959", {"Input1": 60})], {"gain": "bajar"}, off).steps


def test_repeated_block_is_ambiguous(plan):
    blocks = [("TS Drive", {"Gain": 20}), ("TS Drive", {"Gain": 60})]
    advice = plan(blocks, {"gain": "subir"}, step(block="TS Drive", settings={"Gain": "80"}))
    assert "más de una vez" in reason(advice)


@pytest.mark.parametrize(
    ("block", "param", "control"),
    [("SpotBoost", "Bass", "bass"), ("MS 1959", "Input2", "gain"), ("Exciter", "Treble", "treble")],
)
def test_parameters_without_a_mapped_control_are_compared_by_name(plan, block, param, control):
    raw = step(block=block, settings={param: "1"}, based_on=[control])
    assert "al revés" in reason(plan([(block, {param: 5})], {control: "subir"}, raw))
    assert plan([(block, {param: 5})], {control: "bajar"}, raw).steps


def test_mid_cut_goes_the_other_way(plan):
    raw = step(block="DZ DRV", settings={"MidCut": "5"}, based_on=["middle"])
    assert "al revés" in reason(plan([("DZ DRV", {"MidCut": 0})], {"middle": "subir"}, raw))


def test_gain_of_an_echo_is_not_the_gain_of_the_tone(plan):
    raw = step(block="TapeEcho3", settings={"Gain": "1"})
    assert plan([("TapeEcho3", {"Gain": 2})], {"gain": "subir"}, raw).steps


def test_units_and_decimal_commas_are_read(plan):
    delay = step("add", "AnalogDly", {"Time": "375 ms"}, based_on=["delay"])
    advice = plan([], {"delay": "subir"}, delay)
    assert advice.steps[0].settings[0].value == 375
    eq = step(block="ParaEQ", settings={"Q": "0,5"}, based_on=["middle"])
    assert plan([("ParaEQ", {})], {"middle": "subir"}, eq).steps


@pytest.mark.parametrize(
    ("knob", "start", "value", "expected"),
    [
        ("Gain", 3, "500", "se sale de la escala"),
        ("Gain", 3, "-1", "se sale de la escala"),
        ("Gain", 30, "45", None),
        ("Ganancia", 5, "1", "al revés"),
        ("Ganancia", 5, "6", None),
    ],
)
def test_amp_scale_and_spanish_names(report, sheet, catalog, knob, start, value, expected):
    sheet["patches"][0]["amp"]["controls"] = {knob: start}
    request = build_request(report, catalog, validate_song(sheet).song)
    advice = check_reply(reply(step("amp", None, {knob: value})), request, catalog)
    if expected:
        assert expected in reason(advice)
    else:
        assert advice.steps[0].settings[0].compared


def test_unknown_amp_knob_is_marked(report, sheet, catalog):
    sheet["patches"][0]["amp"]["controls"] = {"Cuerpo": 5}
    request = build_request(report, catalog, validate_song(sheet).song)
    advice = check_reply(reply(step("amp", None, {"Cuerpo": "6"})), request, catalog)
    assert not advice.steps[0].settings[0].compared
