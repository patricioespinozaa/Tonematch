# B0001 — False reverb in dry takes with short notes

| field | value |
|---|---|
| **Status** | `fixed` |
| **Severity** | high: wrong suggestions |
| **Author** | p.bastian.2021@gmail.com |
| **Detected** | 2026-12-23, while rehearsing the real-recordings test (F0010) with synthetic audio |
| **Fixed** | 2026-12-23 |
| **Module** | analysis |
| **Affected feature** | F0009 |
| **Issue / PR** | — |

## 1. Symptom

Two dry takes of the same patch, with short, separate notes, get a reverb suggestion. For
example: `bajar reverb (decay ≈ 0,0 s)` (lower reverb).

## 2. How to reproduce it

`tonematch evaluate`, with the `same_tone_staccato` case added in this fix and without the
correction.

- **Expected:** no suggestion.
- **Actual:** `bajar reverb (decay ≈ 0,0 s)`.
- **Environment:** Linux, 30 s synthetic signal.

## 3. Root cause

`Dynamics.reverb_s` gave priority to the measured tail: 3 notes with a tail were enough to
compute an RT60, even if the same take had 30 dry gaps. Those few tails appear by chance,
and the longer the take, the easier it is to collect 3. The evaluation did not see it
because it had no case of short notes without changes.

## 4. Solution

A take is considered dry if it has at least 3 dry gaps and at least as many gaps as tails.
The rule is based on 8 new synthetic takes per condition, of 12 and 30 s:

| condition | tails | dry gaps |
|---|---|---|
| dry (low and medium gain) | 0–5 | 9–42 |
| dry, very saturated | 1–5 | 3–21 |
| dry, with compressor | 0 | 20–50 |
| 375 ms delay | 1–14 | 1 |
| 0.4 to 3 s reverb | 12–43 | 0 |

**Discarded:** raising the minimum of 3 tails. The number of chance tails grows with the
length, so a fixed minimum only moves the problem.

**Result:** pairs of the same patch with short notes that get any suggestion, 8 per cell:

| | 12 s | 20 s | 30 s |
|---|---|---|---|
| before | 4/8 | 6/8 | 7/8 |
| after | 3/8 | 1/8 | 1/8 |

None of the remaining ones is about reverb: at 12 s there are two for delay and one for
Bass; at 20 and 30 s, one for Bass. They are not addressed here.

`tonematch evaluate`: 18/18, 0 false positives and a mean EQ error of 3.3 points. Before:
17/17, 0 and 3.3.

## 5. Regression test

| test | file | fails before the fix | passes after |
|---|---|---|---|
| case `same_tone_staccato` (`test_all_cases_pass`) | `src/tonematch/evaluation/cases.py` | yes | yes |
| `test_reverb_needs_more_tails_than_dry_gaps` | `tests/analysis/test_dynamics.py` | yes | yes |

## 6. Impact

- Comparisons of takes with short notes that suggested changing the reverb should be
  repeated.
- The report format does not change.
- F0009 §11 and `README.md` have the new evaluation result.

## 7. History

| date | author | change |
|---|---|---|
| 2026-12-23 | p.bastian.2021@gmail.com | created and fixed |
