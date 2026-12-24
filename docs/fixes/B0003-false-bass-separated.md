# B0003 — Separated guitars can cause a false Bass suggestion

| field | value |
|---|---|
| **Status** | `fixed` |
| **Severity** | high: wrong suggestions |
| **Author** | patricioespinozaa |
| **Detected** | 2026-12-23, testing F0003 with the real Demucs weights |
| **Fixed** | 2026-12-24 |
| **Module** | analysis · recommendations |
| **Affected feature** | [F0003](../features/F0003-separar-guitarra.md) |
| **OpenSpec change** | [`trust-separated-low-end`](../../openspec/changes/archive/2026-12-24-trust-separated-low-end/proposal.md) |
| **Issue / PR** | [#32](https://github.com/patricioespinozaa/Tonematch/issues/32) |

## 1. Symptom

`tonematch compare --mix` suggests moving Bass up to 40 points when both guitars have the same tone.

## 2. How to reproduce it

`tonematch evaluate` with the cases `song_same_tone` and `song_middle_up` and without the fix, or
section 4 with the real weights.

- **Expected:** no Bass change.
- **Actual:** `bajar bass 35` and `bajar bass 30`.
- **Environment:** Demucs 4.1.0 (`htdemucs_6s`), Python 3.13, Linux, CPU.

## 3. Root cause

Demucs gives part of the low end of the guitar to the bass, or the other way round. ToneMatch
measured the result as if it were an isolated guitar, so an error of the separation had the same
certainty as a real difference.

The error is small where the guitar dominates and grows with how much louder the rest of the song
is in that band.

## 4. Solution

`analysis/separated.py` measures, per band, how much louder the rest of the song is than the
separated guitar. The uncertainty is what the level would change if 2% of the energy of the rest
were in the wrong track:

`|10·log10(1 − 0.02 · rest / guitar)|` dB

`compare` adds it to the noise of the measurement, so the fit gives less weight to those bands. It
is not divided by the number of songs, because Demucs errs in the same direction in all of them.
If the low end is too uncertain, a note says that Bass cannot be judged. If Bass is still
suggested, its confidence is low.

**Measured with the real weights.** Sampled guitars (FluidR3), bass and drums, 24 s. My take and the
guitar of the song are different performances. "Real change" means that the guitar of the song has
6 dB more or less of low end, and that ToneMatch finds it when that guitar is isolated.

| set | | before | after |
|---|---|---|---|
| used to design the fix | false Bass, of 43 without a change | 10 | 0 |
| | real change found, of 20 | 12 | 9 |
| | wrong direction, of 20 | 1 | 0 |
| other notes, tempo, bass and drums | false Bass, of 18 without a change | 2 | 0 |
| | real change found, of 22 | 14 | 12 |
| | wrong direction, of 22 | 0 | 0 |

The first version of the formula, `10·log10(1 + 0.03 · rest / guitar)`, was fixed before looking at
the second set and also gave 0 of 18 and 12 of 22 there. The code review showed that it did not
cover bass left in the guitar track.

**Cost:** some real changes are no longer suggested. They cannot be told apart: before the fix, the
same clean riff got `bajar bass 30` without any change and `bajar bass 40` with a real one.

**Discarded**

- A fixed uncertainty for the low bands: it also hides Bass where the guitar is alone.
- `0.03` instead of `0.02`: no fewer false changes, and it finds 16 real ones of 42 instead of 21.
- Measuring the ratio per frame, with its median: one false change in the first set, and it finds
  17 real ones of 42 instead of 21.
- Correcting the level: songs with the same levels lose very different amounts.

**Limits**

- A false Bass change is still possible if Demucs errs more than that, for example if 3% of the
  bass stays in the guitar, or if the guitar loses 6 dB with a bass only 3 dB louder. It did not
  happen in the 61 comparisons above. The part of the bass left in the guitar was 0.2% or less in
  95% of the mixes, and 2.3% at most.
- Of the 21 real changes that are not suggested, 14 come with the note. In the others, the evidence
  was just not enough.
- No commercial recording with a real take has been tested.

## 5. Regression test

| test | file | fails before the fix | passes after |
|---|---|---|---|
| cases `song_same_tone`, `song_middle_up`, `song_leaked_bass` and `song_several` (`test_all_cases_pass`) | `src/tonematch/evaluation/cases.py` | yes | yes |
| `test_bass_lost_in_the_separation_is_not_suggested` | `tests/test_service.py` | yes | yes |
| `test_bass_covered_by_a_song_is_never_certain` | `tests/recommend/test_engine.py` | yes | yes |
| `test_separated.py` | `tests/analysis/` | new module | yes |

`song_bass_down` checks that a real change is still suggested when it can be measured. It passes
before and after.

## 6. Impact

- Bass suggestions from earlier `--mix` reports should be repeated. The separated guitars in the
  cache are still valid.
- The JSON report keeps its shape and version.
- F0009 §11 and `README.md` have the new evaluation result.

## 7. History

| date | author | change |
|---|---|---|
| 2026-12-24 | patricioespinozaa | created and fixed |
