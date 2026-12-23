# ADR-0003 — Model fitting with uncertainty, validated by a known-answer evaluation

| field | value |
|---|---|
| **Status** | `accepted` (refines ADR-0002: still no LLM, but the fixed rules are replaced) |
| **Date** | 2026-10-31 |
| **Author** | p.bastian.2021@gmail.com |
| **Origin** | F0009 |

## Context

The fixed rules of v0.2 (one control per band, 2 dB threshold) often suggested wrong
changes, and there was no way to measure it.

## Decision

1. Every decision of the algorithm is validated with `tonematch evaluate` (synthetic cases
   with a known answer). A change that lowers the number of correct cases or adds false
   positives is not accepted without an ADR.
2. EQ suggestions come from a least-squares fit with models of each knob, weighted by the
   measured uncertainty, robust and with forward selection. Thresholds are expressed in
   standard errors or in percentiles of the null distribution, not in fixed dB.
3. Cases that cannot be solved without generating false positives are recorded as **known
   limitations** in the evaluation, instead of forcing thresholds.

## Alternatives considered

| alternative | for | against |
|---|---|---|
| Tune fixed rules with real audio | fast | no known truth; not measurable |
| Trained model | could learn interactions | there is no data; opaque |
| Model fitting + evaluation (chosen) | measurable, explainable, thresholds with a statistical basis | depends on the synthetic evaluation representing real audio well |

## Consequences

- **Positive:** 17/17 cases and 0 false positives versus 3/17 and 14; any future change has
  an objective yardstick.
- **Negative:** the evaluation takes ~40 s; validation with real audio is pending.
- **What to update:** `CLAUDE.md` (evaluation rule), `docs/architecture.md`.
