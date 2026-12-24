# B0006 — An effect to adjust first is listed last

| field | value |
|---|---|
| **Status** | `fixed` |
| **Severity** | medium |
| **Author** | patricioespinozaa |
| **Detected** | 2026-12-24, in the redesign of the comparison views ([#39](https://github.com/patricioespinozaa/Tonematch/pull/39)) |
| **Fixed** | 2026-12-24 |
| **Module** | recommendations |
| **Affected feature** | [F0009](../features/F0009-analisis-v2.md) |
| **Issue / PR** | [#44](https://github.com/patricioespinozaa/Tonematch/issues/44) |

## 1. Symptom

The report warns to adjust the effect first, but lists it after every EQ change. The title of the
web report and the live mode name the first suggestion, so they start with the EQ.

## 2. How to reproduce it

Compare with a reference that has another delay and 6 dB more of middle.

- **Expected:** 1. Delay, 2. Middle.
- **Actual:** 1. Middle, 2. Delay.

## 3. Root cause

`recommend` sorted the EQ by size and always added the effects at the end. The warning came later
(F0009, decision 9) and the order was not reviewed.

## 4. Solution

Gain, compressor, effects, EQ. Gain stays first: its own text says so, and distortion changes the
spectrum more than an effect. The warning now says "Ajusta el efecto antes que la ecualización",
so that it does not contradict the Gain when both appear.

**Discarded:** moving only the delay. The warning covers reverb and modulation too.

`tonematch evaluate` gives the same result, because it does not score the order.

## 5. Regression test

| test | file | fails before the fix | passes after |
|---|---|---|---|
| `test_effects_go_after_the_gain_and_before_the_eq` | `tests/recommend/test_engine.py` | yes | yes |

## 6. Impact

- What is suggested does not change, only its order and `priority`.
- Reports already saved keep their order, and `song apply --changes` still uses their numbers.
- The JSON report keeps its shape and version.

## 7. History

| date | author | change |
|---|---|---|
| 2026-12-24 | patricioespinozaa | created and fixed |
