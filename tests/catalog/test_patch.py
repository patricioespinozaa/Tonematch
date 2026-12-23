import pytest

from tonematch.catalog.loader import load_catalog
from tonematch.catalog.patch import PatchError, parse_patch


def parse(text):
    return [(b.effect.name, b.values) for b in parse_patch(text, load_catalog())]


def test_reads_blocks_in_order_with_values():
    assert parse("NYC Muff: Sustain=70, Tone=58 > ZNR > FD Spring: Mix=12") == [
        ("NYC Muff", {"SUSTN": 70, "Tone": 58}),
        ("ZNR", {}),
        ("FD Spring", {"Mix": 12}),
    ]


def test_accepts_pedal_and_tonelib_names_in_any_case():
    assert parse("nyc muff: sustn=70, VOLUME=55") == [("NYC Muff", {"SUSTN": 70, "VOL": 55})]
    # MS 1959 was not seen in ToneLib, but the abbreviation is the same.
    assert parse("ms 1959: middle=40, input1=off") == [("MS 1959", {"MID": 40, "Input1": "OFF"})]


def test_options_signs_and_decimals():
    assert parse("Comp: Attack=slow > ParaEQ: Q=0.5, Gain=-3") == [
        ("Comp", {"ATTCK": "SLOW"}),
        ("ParaEQ", {"Q": 0.5, "Gain": -3}),
    ]


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("NYC Muf", r"¿Quisiste decir NYC Muff\?"),
        ("NYC Muff: Sustan=70", r"¿Quisiste decir Sustain\?"),
        ("NYC Muff: Sustain=170", "Admite 0 a 100"),
        ("NYC Muff: Sustain=nan", "no es válido"),
        ("NYC Muff: Sustain", "Parámetro=valor"),
        ("NYC Muff: Sustain=", "falta el valor"),
        ("NYC Muff: Sustain=1, SUSTN=2", "repetido"),
        ("Comp: Attack=medio", "SLOW / FAST"),
        ("Cry: Sense=0", "no es válido"),
        ("NYC Muff > > ZNR", "bloque vacío"),
        (" > ".join(["ZNR"] * 6), "admite 5"),
    ],
)
def test_errors_are_clear(text, message):
    with pytest.raises(PatchError, match=message):
        parse(text)
