import random

import pytest

from tests.advise.conftest import reply, step
from tonematch.advise.check import _kinds, check_reply
from tonematch.advise.render import patch_text
from tonematch.advise.request import AdviceError, build_request
from tonematch.catalog.patch import PatchError, parse_patch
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
    assert "al revés" in reason(advice)
    assert plan(blocks, {"gain": "subir"}, step("remove", "ZNR")).steps


def test_adding_what_should_be_lowered(plan):
    add = step("add", "Hall", based_on=["reverb"])
    assert "al revés" in reason(plan([("ZNR", {})], {"reverb": "bajar"}, add))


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


def names(advice):
    return [b.effect.name for b in advice.chain]


def replace(old, new, settings=None):
    return step("replace", old, settings, new_block=new)


@pytest.mark.parametrize("action", ["subir", "bajar"])
def test_replace_keeps_the_place(plan, action):
    blocks = [("NYC Muff", {}), ("ZNR", {})]
    advice = plan(blocks, {"gain": action}, replace("NYC Muff", "TS Drive"))
    assert names(advice) == ["TS Drive", "ZNR"]
    assert advice.steps[0].new_block == "TS Drive"


def test_replace_is_compared_with_the_old_block(plan):
    blocks = [("NYC Muff", {"SUSTN": 70})]

    def gain(value):
        return replace("NYC Muff", "TS Drive", {"Gain": value})

    lower = plan(blocks, {"gain": "subir"}, gain("10"))
    assert "al revés" in reason(lower)
    assert names(lower) == ["NYC Muff"]
    assert plan(blocks, {"gain": "subir"}, gain("90")).steps
    assert plan(blocks, {"gain": "bajar"}, gain("10")).steps


@pytest.mark.parametrize(
    ("new", "action", "expected"),
    [
        ("Aco.Sim", "subir", "al revés"),
        ("ZNR", "bajar", "ya está"),
        ("Inventado", "subir", "catálogo"),
        (None, "subir", "catálogo"),
    ],
)
def test_wrong_replacements(plan, new, action, expected):
    blocks = [("NYC Muff", {}), ("ZNR", {})]
    assert expected in reason(plan(blocks, {"gain": action}, replace("NYC Muff", new)))


def test_replacing_something_else_with_what_should_go_down(plan):
    advice = plan([("ZNR", {})], {"gain": "bajar"}, replace("ZNR", "NYC Muff"))
    assert "al revés" in reason(advice)
    assert advice.discarded[0].step == "Reemplazar ZNR por NYC Muff"


@pytest.mark.parametrize(
    ("block", "after", "expected"),
    [
        ("NYC Muff", "ZNR", ["ZNR", "NYC Muff", "Hall"]),
        ("NYC Muff", "Hall", ["ZNR", "Hall", "NYC Muff"]),
        ("Hall", None, ["Hall", "NYC Muff", "ZNR"]),
        ("Hall", "NYC Muff", ["NYC Muff", "Hall", "ZNR"]),
        ("ZNR", "NYC Muff", None),
        ("ZNR", "ZNR", None),
        ("NYC Muff", None, None),
    ],
)
def test_move_keeps_the_values(plan, block, after, expected):
    blocks = [("NYC Muff", {"SUSTN": 70}), ("ZNR", {}), ("Hall", {})]
    advice = plan(blocks, {"gain": "subir"}, step("move", block, after=after))
    if expected is None:
        assert "no cambia nada" in reason(advice)
    else:
        assert names(advice) == expected
        assert {"SUSTN": 70} in [b.values for b in advice.chain]


def test_removals_and_additions_stand_or_fall_together(plan):
    blocks = [("NYC Muff", {}), ("AnalogDly", {})]
    moves = {"gain": "bajar", "reverb": "subir"}
    remove = step("remove", "NYC Muff")
    good = step("add", "Hall", based_on=["reverb"])
    bad = step("add", "Hall", {"Mix": "900"}, based_on=["reverb"])
    swap = replace("AnalogDly", "TapeEcho")
    assert names(plan(blocks, moves, remove, good, swap)) == ["Hall", "TapeEcho"]
    advice = plan(blocks, moves, remove, bad, swap)
    assert names(advice) == ["NYC Muff", "TapeEcho"]
    assert "pueden ir juntos" in advice.discarded[0].reason
    assert "'900' no es válido" in advice.discarded[1].reason


def test_block_cannot_leave_and_come_back(plan):
    steps = [step("remove", "Exciter"), step("add", "Exciter", {"Bass": "20"})]
    advice = plan([("Exciter", {"Bass": 70})], {"bass": "subir", "gain": "subir"}, *steps)
    assert advice.chain[0].values == {"Bass": 70}


def test_new_block_is_set_in_one_step(plan):
    later = step(block="TS Drive", settings={"Gain": "10"})
    first = replace("NYC Muff", "TS Drive")
    advice = plan([("NYC Muff", {"SUSTN": 70})], {"gain": "subir"}, first, later)
    assert advice.chain[0].values == {}
    assert "otro paso ya" in advice.discarded[0].reason


@pytest.mark.parametrize(
    ("old", "new", "control", "accepted"),
    [
        (("Room", {"Decay": 25, "Mix": 20}), ("FD Spring", {"Mix": "60"}), "reverb", True),
        (
            ("Room", {"Decay": 25, "Mix": 60}),
            ("Hall", {"Decay": "26", "Mix": "0"}),
            "reverb",
            False,
        ),
        (("DZ DRV", {"MID": 30, "MidCut": 0}), ("MS 800", {"MID": "60"}), "middle", True),
        (("HG THRTTL", {"MdCut": 18}), ("MS 800", {"MID": "82"}), "middle", True),
    ],
)
def test_replacement_compares_each_control_with_itself(plan, old, new, control, accepted):
    raw = step("replace", old[0], new[1], new_block=new[0], based_on=[control])
    assert bool(plan([old], {control: "subir"}, raw).steps) is accepted


def test_replacement_without_a_known_value_is_marked(plan):
    raw = replace("NYC Muff", "TS Drive", {"Gain": "90", "Tone": "50"})
    settings = plan([("NYC Muff", {})], {"gain": "bajar"}, raw).steps[0].settings
    assert [s.compared for s in settings] == [False, True]


@pytest.mark.parametrize(
    ("old", "new", "values"),
    [
        (("HG THRTTL", {"MdCut": 0}), "MS 800", {"MID": "90"}),
        (("MS 800", {"MID": 50}), "HG THRTTL", {"MdCut": "40"}),
        (("DZ DRV", {"MID": 30}), "HG THRTTL", {"MdCut": "80"}),
    ],
)
@pytest.mark.parametrize("action", ["subir", "bajar"])
def test_mid_cut_and_middle_knob_are_marked_as_not_compared(plan, old, new, values, action):
    raw = step("replace", old[0], values, new_block=new, based_on=["middle"])
    settings = plan([old], {"middle": action}, raw).steps[0].settings
    assert [s.compared for s in settings] == [False]


def test_move_can_change_values(plan):
    blocks = [("NYC Muff", {"SUSTN": 70}), ("ZNR", {})]

    def move(value):
        raw = step("move", "NYC Muff", {"Sustain": value}, after="ZNR")
        return plan(blocks, {"gain": "subir"}, raw)

    assert move("85").chain[1].values == {"SUSTN": 85}
    assert "al revés" in reason(move("50"))
    assert names(move("50")) == ["NYC Muff", "ZNR"]


def test_rejected_replacement_can_be_tried_again(plan):
    steps = [replace("NYC Muff", "TS Drive", {"Gain": v}) for v in ("10", "90")]
    advice = plan([("NYC Muff", {"SUSTN": 70})], {"gain": "subir"}, *steps)
    assert advice.chain[0].values == {"Gain": 90}


def test_removed_block_cannot_be_a_replacement(plan):
    steps = [step("remove", "TS Drive"), replace("NYC Muff", "TS Drive")]
    advice = plan([("NYC Muff", {}), ("TS Drive", {})], {"gain": "bajar"}, *steps)
    assert names(advice) == ["NYC Muff", "TS Drive"]


def test_move_to_the_same_place_keeps_its_values(plan):
    raw = step("move", "NYC Muff", {"Sustain": "85"}, after="ZNR")
    advice = plan([("ZNR", {}), ("NYC Muff", {"SUSTN": 70})], {"gain": "subir"}, raw)
    assert advice.steps[0].action == "set"
    assert advice.chain[1].values == {"SUSTN": 85}


def test_mid_cuts_are_compared_with_each_other(plan):
    raw = step("replace", "DZ DRV", {"MdCut": "60"}, new_block="HG THRTTL", based_on=["middle"])
    advice = plan([("DZ DRV", {"MID": 30, "MidCut": 0})], {"middle": "subir"}, raw)
    assert "al revés" in reason(advice)


def test_new_amp_needs_an_input(plan):
    off = step("add", "MS 1959", {"Input1": "OFF", "Input2": "OFF"})
    assert "sin ninguna entrada" in reason(plan([], {"gain": "subir"}, off))


def test_unused_input_of_a_new_amp_can_be_off(plan):
    amp = step("add", "MS 1959", {"Input1": "70", "Input2": "OFF"})
    assert plan([], {"gain": "subir"}, amp).steps


def test_block_cannot_be_added_twice(plan):
    advice = plan([("ZNR", {})], {"gain": "subir"}, step("add", "ZNR"))
    assert "ya está en tu patch" in reason(advice)


def test_repeating_a_described_value_does_not_lose_the_step(plan):
    blocks = [("LowPassFL", {"FREQ": 60, "Sense": "FST100"})]
    again = step(block="LowPassFL", settings={"Sense": "FST100", "FREQ": "70"})
    assert plan(blocks, {"gain": "subir"}, again).chain[0].values["FREQ"] == 70


def test_thousands_comma_is_not_a_decimal(plan):
    delay = step("add", "AnalogDly", {"Time": "1,500 ms"}, based_on=["delay"])
    assert "no es válido" in reason(plan([], {"delay": "subir"}, delay))


@pytest.mark.parametrize("block", ["PDL Drive", "SpotBoost", "OutputBST"])
def test_gain_blocks_without_a_mapped_control(plan, block):
    add = step("add", block)
    assert "al revés" in reason(plan([("ZNR", {})], {"gain": "bajar"}, add))
    assert plan([("ZNR", {})], {"gain": "subir"}, add).steps


def test_off_is_never_an_increase(plan):
    off = step(block="MS 1959", settings={"Input1": "OFF"})
    assert "al revés" in reason(plan([("MS 1959", {})], {"gain": "subir"}, off))


def test_amp_scale_does_not_change_with_the_steps(report, sheet, catalog):
    sheet["patches"][0]["amp"]["controls"] = {"Gain": 20, "Bass": 8}
    report["suggestions"] = [
        {"control_id": "gain", "action": "bajar"},
        {"control_id": "bass", "action": "subir"},
    ]
    request = build_request(report, catalog, validate_song(sheet).song)
    steps = [step("amp", None, {"Gain": "9"}), step("amp", None, {"Bass": "15"})]
    assert len(check_reply(reply(*steps), request, catalog).steps) == 2


def test_random_plans_always_leave_a_valid_patch(report, catalog):
    rng = random.Random(4)
    effects = list(catalog.effects.values())

    def values(effect):
        chosen = rng.sample(effect.params, min(3, len(effect.params)))
        texts = {}
        for p in chosen:
            options = [*p.options, *p.special]
            if p.range:
                options.append(str(rng.randint(*map(int, p.range))))
            if options:
                texts[p.id] = rng.choice(options)
        return texts

    applied = 0
    for _ in range(1500):
        pool = rng.sample(effects, 7)
        text = " > ".join(
            f"{e.name}: " + ", ".join(f"{k}={v}" for k, v in values(e).items() if v != "0")
            for e in pool[: rng.randint(1, 5)]
        )
        try:
            patch = parse_patch(text, catalog)
        except PatchError:  # a value that the parameter excludes
            continue
        report["device"]["patch"] = [b.to_dict() for b in patch]
        controls = rng.sample(["gain", "compressor", "reverb", "bass"], 3)
        moves = {c: rng.choice(["subir", "bajar"]) for c in controls}
        report["suggestions"] = [{"control_id": c, "action": a} for c, a in moves.items()]
        steps = []
        for _ in range(4):
            action = rng.choice(["set", "add", "remove", "move", "replace"])
            block, new, after = (rng.choice(pool) for _ in range(3))
            settings = values(new if action == "replace" else block)
            names_ = {"new_block": new.name, "after": after.name, "based_on": controls}
            steps.append(step(action, block.name, settings, **names_))
        advice = check_reply(reply(*steps), build_request(report, catalog), catalog)

        applied += len(advice.steps)
        assert len(advice.steps) + len(advice.discarded) == len(steps)
        if advice.chain:
            assert parse_patch(patch_text(advice.chain), catalog) == list(advice.chain)
        for kind, action in moves.items():
            before, after = (
                sum(kind in _kinds(b.effect) for b in chain) for chain in (patch, advice.chain)
            )
            assert after >= before if action == "subir" else after <= before
    assert applied > 1000
