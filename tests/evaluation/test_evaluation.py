"""La evaluación con respuesta conocida debe pasar entera (es la red de seguridad del algoritmo).

Tarda ~40 s. Para saltarla mientras se itera: `pytest -m "not slow"`.
"""

import pytest

from tonematch.evaluation.cases import CASES
from tonematch.evaluation.run import current_analyzer, evaluate, score_case, summary


@pytest.mark.slow
def test_all_cases_pass():
    results = evaluate(current_analyzer)
    failing = [
        (r.name, r.missing, r.wrong_direction, r.false_positives, r.got)
        for r in results
        if not r.passed and not r.known_limit
    ]
    assert not failing
    s = summary(results)
    assert s["false_positives"] == 0
    assert s["eq_mean_error_points"] <= 15


def test_scoring_rules():
    case = next(c for c in CASES if c.name == "eq_middle_up")
    ok = score_case(case, [{"control_id": "middle", "action": "subir", "knob_delta": 40}])
    assert ok.passed and ok.eq_error_points == 0
    wrong = score_case(case, [{"control_id": "middle", "action": "bajar", "knob_delta": 40}])
    assert not wrong.passed and wrong.wrong_direction == ["middle"]
    extra = score_case(
        case,
        [
            {"control_id": "middle", "action": "subir", "knob_delta": 40},
            {"control_id": "gain", "action": "subir", "knob_delta": 10},
        ],
    )
    assert extra.false_positives == ["gain"]
