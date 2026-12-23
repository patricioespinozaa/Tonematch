"""Translation of suggestions to real parameters (F0002), without audio."""

import pytest

from tonematch.catalog.loader import load_catalog
from tonematch.catalog.patch import parse_patch
from tonematch.recommend.device import map_to_device
from tonematch.recommend.engine import Suggestion

SCALES = {"bass": 1.5, "middle": 1.5, "treble": 1.5, "presence": 1.5}
LABELS = {
    "gain": "Gain",
    "bass": "Bass",
    "middle": "Middle",
    "treble": "Treble",
    "presence": "Presence",
    "compressor": "Compresor",
    "reverb": "Reverb",
    "delay": "Delay",
    "graphic_eq": "EQ gráfico",
}


def sug(control, action="subir", points=None, num=None, db=None, label=None):
    name = label or LABELS[control]
    return Suggestion(name, action, points, "", 1, control, value_num=num, value_db=db)


def run(patch, *suggestions):
    catalog = load_catalog()
    blocks = None if patch is None else parse_patch(patch, catalog)
    return map_to_device(list(suggestions), catalog, blocks, SCALES)


def test_gain_goes_to_the_drive_with_its_real_name():
    (t,) = run("NYC Muff: Sustain=70 > ZNR", sug("gain", points=20))
    assert t.text == "NYC Muff · Sustain: 70 → 90"
    assert (t.status, t.block, t.changes[0].param) == ("in_patch", "NYC Muff", "SUSTN")


def test_amp_goes_before_drive_for_gain():
    (t,) = run("TS Drive: Gain=10 > MS 800: Gain=70", sug("gain", "bajar", 20))
    assert t.text == "MS 800 · Gain: 70 → 50"


def test_points_are_a_share_of_the_real_range():
    (t,) = run("FD B-MAN: Bass=60", sug("bass", points=30))
    assert t.changes[0].to == 93 and t.learn_points == 30
    (t,) = run("EP Stomp: Treble=0", sug("treble", "bajar", 30))
    assert t.changes[0].to == -6


def test_change_is_clipped_and_learning_uses_what_moved():
    (t,) = run("MS 800: Treble=95", sug("treble", points=20))
    assert t.changes[0].to == 100 and "tope" in t.text and t.learn_points == 5
    (t,) = run("MS 800: Treble=100", sug("treble", points=20))
    assert "ya está en 100" in t.text and t.learn_points == 0


def test_unknown_current_value_gives_only_the_delta():
    for patch in ("MS 1959", "MS 1959: Input1=OFF"):
        (t,) = run(patch, sug("gain", points=20))
        assert t.text == "MS 1959 · Input1: +20" and t.changes[0].to is None


def test_inverted_control():
    (t,) = run("HG THRTTL: MdCut=46", sug("middle", points=20))
    assert t.changes[0].to == 26 and "al revés" in t.text and t.learn_points is None


def test_missing_control_says_so_and_offers_an_eq():
    (t,) = run("NYC Muff > ZNR", sug("middle", points=30))
    assert t.status == "not_in_patch" and t.changes == []
    assert "no tiene Middle" in t.text and "Gt GEQ7 con 800 en +4 dB" in t.text


def test_equalizer_in_patch_is_used_when_there_is_no_amp():
    (t,) = run("NYC Muff > Gt GEQ: 800=-2", sug("middle", points=20))
    assert t.text == "Gt GEQ · 800: −2 → 1 dB" and t.learn_points is None


def test_graphic_eq_uses_nearest_band_and_accumulates():
    a, b = run("ZNR", sug("graphic_eq", num=1250, db=5.0), sug("graphic_eq", num=1600, db=-2.0))
    assert a.status == "to_add" and a.text == "Agrega Gt GEQ7 · 1.6k: 0 → 5 dB"
    assert b.text == "Gt GEQ7 · 1.6k: 5 → 3 dB"


def test_delay_time_in_ms_and_block_that_fits():
    (t,) = run("TapeEcho: Time=561", sug("delay", num=375.2))
    assert t.text.startswith("TapeEcho · Time: 561 → 375 ms")
    (t,) = run("SlapBackD", sug("delay", num=375))
    assert t.status == "to_add" and t.text.startswith(
        "SlapBackD no llega a 375 ms. Agrega AnalogDly"
    )


def test_reverb_is_a_trial_step_not_seconds():
    (t,) = run("Room: Decay=10", sug("reverb", num=1.9))
    assert t.changes[0].to == 16 and "paso de prueba" in t.text
    # Decay at its limit: Mix is tried.
    (t,) = run("Room: Decay=30, Mix=40", sug("reverb", num=1.9))
    assert t.changes[0].param == "Mix" and t.changes[0].to == 60
    (t,) = run("ZNR", sug("reverb", num=1.9))
    assert "Agrega Hall" in t.text and "1,9 s" in t.text and t.changes == []
    (t,) = run("ZNR", sug("reverb", num=0.8))
    assert "Agrega Room" in t.text


def test_lowering_something_the_patch_does_not_have():
    for control in ("reverb", "compressor"):
        (t,) = run("NYC Muff", sug(control, "bajar", num=0.0))
        assert t.status == "not_in_patch" and "amplificador" in t.text


def test_compressor_and_modulation():
    (t,) = run("Comp: Sense=6", sug("compressor"))
    assert t.changes[0].to == 8
    (t,) = run("Tremolo", sug("modulation", num=5.0, label="Trémolo"))
    assert t.status == "in_patch" and "Rate" in t.text and t.changes == []
    (t,) = run("Tremolo", sug("modulation", num=1.0, label="Chorus"))
    assert "Agrega StereoCho" in t.text


def test_full_patch_asks_to_replace_a_block():
    (t,) = run("Comp > TS Drive > MS 800 > ZNR > Room", sug("delay", num=375))
    assert "reemplaza uno" in t.text


@pytest.mark.parametrize("patch", [None, "ZNR", "Comp > MS 800 > AnalogDly > Room"])
def test_every_control_gets_a_target(patch):
    suggestions = [
        *[sug(c, a, 20) for c in ("gain", *SCALES) for a in ("subir", "bajar")],
        *[sug("compressor", a) for a in ("bajar", "subir")],
        *[sug("reverb", a, num=1.0) for a in ("bajar", "subir")],
        sug("graphic_eq", num=2500, db=4.0),
        sug("delay", num=375),
        sug("modulation", num=5.0, label="Trémolo"),
        sug("modulation", num=1.0, label="Chorus"),
    ]
    targets = run(patch, *suggestions)
    assert len(targets) == len(suggestions) and all(t.text for t in targets)
    for t in targets:
        for c in t.changes:
            assert c.to is None or c.range[0] <= c.to <= c.range[1]


def test_without_patch_there_are_no_invented_values():
    (mid, delay) = run(None, sug("middle", points=30), sug("delay", num=375))
    assert mid.status == delay.status == "no_patch"
    assert mid.text == "MID de tu bloque de ampli: +30 % del recorrido" and mid.changes == []
    assert delay.text.startswith("AnalogDly (o el delay que ya uses) · Time: 375 ms")
