import copy
import json
from importlib import resources

import pytest

from tonematch.catalog.loader import CatalogError, UnknownName, load_catalog, parse_catalog

RAW = json.loads(
    resources.files("tonematch.catalog").joinpath("g1x_four.json").read_text(encoding="utf-8")
)


def test_catalog_is_complete():
    catalog = load_catalog()
    counts = {c: 0 for c in catalog.categories}
    for effect in catalog.effects.values():
        counts[effect.category] += 1
    assert counts == {
        "dynamics": 10,
        "filter": 13,
        "drive": 22,
        "amp": 16,
        "cabinet": 16,
        "modulation": 22,
        "sfx": 4,
        "delay": 16,
        "reverb": 11,
        "pedal": 17,
    }
    assert catalog.firmware == "2.00" and catalog.max_effects == 5


def test_catalog_known_ranges():
    catalog = load_catalog()
    assert catalog.effects["FD B-MAN"].param("Bass").range == (10, 120)
    assert catalog.effects["TapeEcho"].param("Time").range == (1, 2000)
    assert catalog.effects["Room"].param("Decay").range == (1, 30)
    assert catalog.effects["ZNR"].param("DETCT").options == ("GTRIN", "EFXIN")


def test_catalog_every_amp_has_gain_bass_and_treble():
    for effect in load_catalog().effects.values():
        if effect.category == "amp":
            assert {"gain", "bass", "treble"} <= set(effect.controls), effect.name


def test_unconfirmed_data_is_marked_with_a_reason():
    catalog = load_catalog()
    assert catalog.effects["SlapBackD"].param("SubDv").unconfirmed
    assert catalog.effects["Dual DLY"].param("TimeA").unconfirmed
    assert catalog.effects["TheVibe"].guitar_lab is None and catalog.effects["TheVibe"].unconfirmed
    assert all(e["unconfirmed"] for e in RAW["newer_effects"])


def test_newer_effect_is_explained():
    with pytest.raises(UnknownName, match="posterior a la lista oficial"):
        load_catalog().find_effect("dynadelay")


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda e: e["params"][0].update(range=[10, 0]), r"dynamics\[0\].*params\[0\]"),
        (lambda e: e["params"][0].pop("range"), "'range', 'options' o 'raw'"),
        (lambda e: e["controls"].update(gain={"param": "Nada"}), "controls.gain"),
        (lambda e: e.update(name="ZNR"), "repetido"),
        (lambda e: e["params"][0].update(id="Tone"), "repetidos"),
    ],
)
def test_malformed_catalog_reports_where(change, message):
    data = copy.deepcopy(RAW)
    change(data["categories"]["dynamics"][0])
    with pytest.raises(CatalogError, match=message):
        parse_catalog(data)
