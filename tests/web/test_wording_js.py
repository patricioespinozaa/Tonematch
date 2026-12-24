"""Tests of `web/static/js/wording.js` (F0016), the sentences that sum up reports and takes."""

import json

import pytest


def _suggestion(control, action="subir", control_id=None, **extra):
    return {
        "control": control,
        "action": action,
        "control_id": control_id or control.lower(),
        **extra,
    }


COMPRESSOR = _suggestion("Compresor", control_id="compressor")
MIDDLE = _suggestion("Middle")
TREBLE_DOWN = _suggestion("Treble", "bajar")


def _report(suggestions=(), thresholds=None, **bands):
    levels = {"low": 0, "low_mid": 0, "mid": 0, "high_mid": 0, "presence": 0, **bands}
    return {
        "suggestions": list(suggestions),
        "diff": {"band_db": levels},
        "summary": {"band_threshold_db": 2.0, "band_thresholds_db": thresholds or {}},
    }


def _take(distance, suggestions=(), applied=()):
    return {"distance_db": distance, "suggestions": list(suggestions), "applied": list(applied)}


@pytest.fixture
def say(run_js):
    def call(function, *args):
        return run_js("wording.js", f"m.{function}({','.join(json.dumps(a) for a in args)})")

    return call


@pytest.mark.parametrize(
    ("suggestions", "title"),
    [
        ([COMPRESSOR, MIDDLE], "Sube el compresor y después Middle"),
        ([MIDDLE, TREBLE_DOWN, COMPRESSOR], "Sube Middle y después baja Treble"),
        ([TREBLE_DOWN], "Baja Treble"),
        (
            [
                _suggestion(
                    "EQ gráfico",
                    control_id="graphic_eq",
                    value="+4,0 dB en 1,2 kHz",
                    value_num=1250.0,
                )
            ],
            "Sube el EQ gráfico en 1,2 kHz",
        ),
        ([MIDDLE, _suggestion("Delay")], "Sube Middle y después agrega un delay"),
        ([_suggestion("Chorus", control_id="modulation")], "Agrega un chorus"),
        ([_suggestion("Modulación", "bajar", "modulation")], "Baja la modulación"),
        ([_suggestion("Reverb", "bajar")], "Baja la reverb"),
    ],
)
def test_title_says_what_to_move(say, suggestions, title):
    assert say("reportTitle", _report(suggestions)) == title


def test_title_without_suggestions(say):
    assert say("reportTitle", _report()) == "Tu tono ya se parece a la referencia"
    left = _report(presence=-4.4)
    assert say("reportTitle", left) == "No hay un cambio claro que sugerir"
    assert "Presencia (−4,4 dB)" in say("nothingToMove", left)


def test_what_rounds_to_zero_has_no_sign(run_js):
    values = run_js("format.js", "[0.04, -0.04, 0, 0.05, -2.44].map(m.signed)")
    assert values == ["0,0", "0,0", "0,0", "+0,1", "−2,4"]


def test_direction_uses_the_threshold_of_the_band(say):
    assert say("direction", 5, 2) == "up"
    assert say("direction", -4.4, 2) == "down"
    assert say("direction", -1.9, 2) is None


@pytest.mark.parametrize(
    ("bands", "title"),
    [
        ({"mid": 5}, "A tu tono le faltan medios"),
        (
            {"low_mid": 5, "mid": 3, "presence": -4.4, "low": -2.4},
            "A tu tono le faltan graves-medios y le sobra presencia",
        ),
        ({"low": -3}, "A tu tono le sobran graves"),
        ({"low": 1}, "Tus bandas están dentro del umbral"),
        ({"low": 3, "thresholds": {"low": 3.5}}, "Tus bandas están dentro del umbral"),
    ],
)
def test_bands_title(say, bands, title):
    assert say("bandsTitle", _report(**bands)) == title


def test_effects_title(say):
    def title(reverb, delay, modulation):
        verdicts = {"reverb": reverb, "delay": delay, "modulation": modulation}
        return say("effectsTitle", {k: {"verdict": v} for k, v in verdicts.items()})

    assert title("más reverb", "similar", "sin medir") == "Efectos: referencia con más reverb"
    assert title("similar", "similar", "similar") == "Efectos: sin diferencias claras"
    assert title("sin medir", "similar", "sin medir").endswith("falta medir reverb y modulación")


@pytest.mark.parametrize(
    ("distances", "title", "detail"),
    [
        ([3.1], "Empiezas a 3,1 dB de la referencia", "Sube otra toma"),
        ([3.1, 2.2, 1.1], "Llegaste al objetivo en la toma 3", "un 65 % más cerca"),
        ([4, 2, 3, 1.5], "Llegaste al objetivo en la toma 2", "más cerca"),
        ([4, 1, 1.9], "Llegaste al objetivo en la toma 2 y la última sigue dentro", "más cerca"),
        ([4, 1, 3, 2.5], "Llegaste al objetivo en la toma 2, pero la última no llega", "un 38 %"),
        ([4, 3, 4], "La última toma se alejó de la referencia", "misma distancia"),
        ([4, 3.5, 3], "Te estás acercando", "un 25 % más cerca"),
        ([4, 1, 3], "Llegaste al objetivo en la toma 2, pero la última se alejó", "un 25 %"),
        ([4, 2.5, 3], "La última toma se alejó de la referencia", "un 25 % más cerca"),
        ([3.1, 3.8], "Te alejaste de la referencia", "más lejos"),
        ([3.1, 3.1], "Sigues a la misma distancia", "misma distancia"),
        ([0, 0], "Llegaste al objetivo en la toma 1", "misma distancia"),
        ([0, 2], "Te alejaste de la referencia", "más lejos"),
    ],
)
def test_progress(say, distances, title, detail):
    result = say("progress", [_take(d) for d in distances])
    assert result["title"] == title
    assert detail in result["detail"]


def test_story_of_a_take(say):
    take = _take(3.1, ["subir Compresor", "subir Middle"], [0])
    assert say("takeStory", take, _take(2.2)) == {
        "changes": "Aplicaste: subir Compresor",
        "effect": "De 3,1 a 2,2 dB en la toma siguiente",
    }
    last = _take(1.1, ["bajar Treble"])
    assert say("takeStory", last) == {
        "changes": "Queda por probar: bajar Treble",
        "effect": "Todavía no marcas nada como aplicado",
    }
    assert say("takeStory", last, _take(1))["changes"] == "Sugerido: bajar Treble"
    assert say("takeStory", _take(1))["changes"] == "Sin cambios sugeridos"
    old = {"mean_abs_db": 2, "suggestions": [], "applied": []}  # saved before F0009
    assert say("takeStory", old, _take(1))["effect"] == "De 2,0 a 1,0 dB en la toma siguiente"
