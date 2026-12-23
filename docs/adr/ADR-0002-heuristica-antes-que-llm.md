# ADR-0002 — Measure with DSP and decide with rules; the LLM comes later

| field | value |
|---|---|
| **Status** | `accepted` |
| **Date** | 2026-10-30 |
| **Author** | p.bastian.2021@gmail.com |
| **Origin** | F0001 |

## Context

Suggestions could be generated with fixed rules, with a trained model, or by asking an LLM
(Claude) for them based on the audio or its measurements.

## Decision

1. The **measurements** (bands, brightness, saturation, dynamics) are always computed with
   deterministic DSP in `analysis/`. An LLM is never asked to "listen".
2. The **suggestions** in v0.1 come from explainable rules in `recommend/rules.py`.
3. An LLM may be used later (F0004) to translate the JSON report into concrete catalog
   parameters and explain them, receiving only numbers, never the audio.

## Alternatives considered

| alternative | for | against |
|---|---|---|
| Rules (chosen) | testable, free, no network, explainable | rigid; they need calibration |
| Trained model | could capture complex relationships | there is no training data |
| LLM directly | flexible, knows the gear | not measurable, can make things up, cost per call |

## Consequences

- **Positive:** reproducible results; the JSON report is the stable interface to a future
  LLM.
- **Negative:** quality depends on calibrating thresholds with real audio.
- **What to update:** `CLAUDE.md` (rule: do not put LLM logic in `analysis/`).
