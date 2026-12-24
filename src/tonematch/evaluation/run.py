"""Runs the evaluation cases and summarizes hits, false positives and errors.

Usage: `tonematch evaluate` (or `python -m tonematch.evaluation.run`).
An "analyzer" is any function (mine, refs, sr, mix) -> list of suggestions as dicts with
`control_id`, `action`, `knob_delta` and `value` (optional): that way different versions of
the algorithm can be compared with the same cases.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field

import numpy as np

from tonematch.evaluation.cases import CASES, EQ_CONTROLS, Case
from tonematch.evaluation.synth import SR

Analyzer = Callable[[np.ndarray, list[np.ndarray], int, np.ndarray | None], list[dict]]


@dataclass
class CaseResult:
    name: str
    description: str
    passed: bool
    missing: list[str] = field(default_factory=list)
    wrong_direction: list[str] = field(default_factory=list)
    false_positives: list[str] = field(default_factory=list)
    eq_error_points: float | None = None
    effect_error: dict[str, float] = field(default_factory=dict)
    got: list[str] = field(default_factory=list)
    seconds: float = 0.0
    known_limit: str | None = None


def score_case(case: Case, suggestions: list[dict]) -> CaseResult:
    by_id: dict[str, dict] = {}
    for s in suggestions:
        by_id.setdefault(s["control_id"], s)
    res = CaseResult(
        case.name,
        case.description,
        passed=False,
        got=[
            f"{s['action']} {s['control_id']}"
            + (f" {s['knob_delta']}" if s.get("knob_delta") else "")
            + (f" ({s['value']})" if s.get("value") else "")
            for s in suggestions
        ],
    )
    for control, direction in case.expect.items():
        if control not in by_id:
            res.missing.append(control)
        elif by_id[control]["action"] != direction:
            res.wrong_direction.append(control)
    res.false_positives = sorted(c for c in by_id if c in case.forbidden)

    if case.eq_truth_db:
        errors = []
        for control in EQ_CONTROLS:
            truth = case.truth_points(control)
            s = by_id.get(control)
            got = 0.0
            if s and s.get("knob_delta"):
                got = s["knob_delta"] * (1 if s["action"] == "subir" else -1)
            if truth or s:
                errors.append(abs(got - truth))
        res.eq_error_points = round(float(np.mean(errors)), 1) if errors else None

    for key, truth in case.effect_truth.items():
        control = key.split("_")[0]
        s = by_id.get(control)
        if s and isinstance(s.get("value_num"), (int, float)):
            res.effect_error[key] = round(abs(s["value_num"] - truth), 2)

    res.passed = not (res.missing or res.wrong_direction or res.false_positives)
    res.known_limit = case.known_limit
    return res


def evaluate(analyzer: Analyzer, cases: list[Case] = CASES) -> list[CaseResult]:
    results = []
    for case in cases:
        mine, refs = case.render()
        t0 = time.perf_counter()
        suggestions = analyzer(mine, refs, SR, case.mix(refs))
        r = score_case(case, suggestions)
        r.seconds = round(time.perf_counter() - t0, 2)
        results.append(r)
    return results


def summary(results: list[CaseResult]) -> dict:
    """Summary. Cases marked as a known limitation are reported separately."""
    scored = [r for r in results if not r.known_limit]
    eq_err = [r.eq_error_points for r in scored if r.eq_error_points is not None]
    return {
        "passed": sum(r.passed for r in scored),
        "total": len(scored),
        "known_limits": [r.name for r in results if r.known_limit],
        "false_positives": sum(len(r.false_positives) for r in scored),
        "missing": sum(len(r.missing) + len(r.wrong_direction) for r in scored),
        "eq_mean_error_points": round(float(np.mean(eq_err)), 1) if eq_err else None,
    }


def format_table(results: list[CaseResult]) -> str:
    lines = [
        "| caso | ok | faltan | sobran | error EQ (pts) | sugerido |",
        "|---|---|---|---|---|---|",
    ]
    for r in results:
        status = "sí" if r.passed else ("límite" if r.known_limit else "NO")
        lines.append(
            f"| {r.name} | {status} | {', '.join(r.missing + r.wrong_direction) or '—'} "
            f"| {', '.join(r.false_positives) or '—'} | {r.eq_error_points if r.eq_error_points is not None else '—'} "
            f"| {'; '.join(r.got) or '(nada)'} |"
        )
    s = summary(results)
    lines += [
        "",
        (
            f"**{s['passed']}/{s['total']} casos correctos** · falsos positivos: {s['false_positives']} "
            f"· sugerencias que faltan: {s['missing']} · error medio EQ: {s['eq_mean_error_points']} puntos"
        ),
    ]
    for r in results:
        if r.known_limit:
            lines.append(f"\n_Limitación conocida ({r.name}): {r.known_limit}_")
    return "\n".join(lines)


def current_analyzer(
    mine: np.ndarray, refs: list[np.ndarray], sr: int, mix: np.ndarray | None = None
) -> list[dict]:
    from tonematch.service import compare_arrays

    return [s.to_dict() for s in compare_arrays(mine, refs, sr, mix=mix).suggestions]


def main(json_path: str | None = None) -> int:
    results = evaluate(current_analyzer)
    print(format_table(results))
    if json_path:
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(
                {"summary": summary(results), "cases": [asdict(r) for r in results]},
                f,
                indent=2,
                ensure_ascii=False,
            )
    return 0 if all(r.passed or r.known_limit for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
