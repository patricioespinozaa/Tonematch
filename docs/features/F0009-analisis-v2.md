# F0009 — Analysis v2: robust measurements, model fitting, calibration and effects

| field | value |
|---|---|
| **Status** | `implemented` (v0.3.0) |
| **Type** | feature |
| **Author** | p.bastian.2021@gmail.com |
| **Reviewer** | self-review |
| **Created** | 2026-10-31 |
| **Last updated** | 2026-12-23 |
| **Document version** | 1.1 |
| **Module** | analysis · recommendations · calibration · evaluation · web · CLI |
| **OpenSpec change** | N/A |
| **Issue** | — |
| **Branch / PR** | — |
| **Related** | F0001 (replaces its heuristics), F0007 (interface), ADR-0002, ADR-0003 |

## 0. Summary

Suggestions are now based on much more reliable measurements: the shape of the spectrum is compared
with 20 bands and their uncertainty, the minimum combination of knobs that explains the difference
is computed, saturation is told apart from compression, and reverb, delay, tremolo and chorus are
detected. The tool learns how much each knob moves on your gear as you mark changes as applied. In
the known-answer evaluation it goes from 3/17 to 17/17 cases without false positives.

## 1. Context and problem

- **Problem:** the F0001 heuristics (5 bands, fixed 2 dB threshold, one rule per band, flatness as
  saturation) often suggested wrong changes: they mistook a different take for a tone change, spread
  one effect across neighboring knobs and did not detect time-based effects.
- **Current state:** F0001 v0.2.
- **Evidence:** the evaluation in this document (§11) on v0.2: 3/17 cases, 14 false positives, mean EQ
  error of 21 points. Before this feature there was no way to measure it.

## 2. Goal and success metrics

When it is done, the musician gets suggestions that only appear when the difference exceeds the
measurement uncertainty, with the right size and in the right order, and the project has an automatic
evaluation that proves it.

| metric | v0.2 | target | v0.3 | how it is measured |
|---|---|---|---|---|
| Correct cases (evaluation) | 3/17 | ≥ 15/17 | **17/17** | `tonematch evaluate` |
| False positives | 14 | 0 | **0** | same |
| Mean EQ error | 21.0 pts | ≤ 10 pts | **3.3 pts** | same (0–100 points) |
| Uncertainty calibration (RMS of z, takes of the same patch) | — | 0.8–1.2 | **0.97** | script in §11 |
| Time, 30 s + 2 references | < 1 s | < 10 s | **2.6 s** | stopwatch |

## 3. Users

| user | what they need | what changes for them |
|---|---|---|
| Musician | suggestions they can trust | less noise, confidence per suggestion, warnings, effects, automatic calibration |
| Contributor | to know whether a change improves or worsens | `tonematch evaluate` and a `slow` test that runs it |
| System / LLM (F0004) | rich, stable data | report v0.3 with curve, fit, character, effects |

## 4. Scope

### 4.1 Included

0. **Known-answer evaluation** (`evaluation/`): synthetic guitar (Karplus-Strong), patches with RBJ
   filters, compressor, drive, reverb, delay, tremolo and chorus; 20 cases (17 scored + 3 known
   limitations).
1. **Spectral curve** in 20 third-octave bands (100 Hz–8 kHz), overlapping filters, median in dB,
   normalized, with **measurement noise per band**.
2. **Model fitting** of Bass/Middle/Treble/Presence: least squares weighted by 1/σ², robust (Huber),
   with **forward selection**, standard error per knob and residual.
3. **Saturation** from clipping (crest factor), confirmed with sustain or inharmonicity (pitch with
   YIN).
4. **Dynamics per note**: attack, sustain (0 to −10 dB), level range; tells compressor from gain.
5. **Adaptive threshold**: noise of both takes + disagreement between references + penalty for a
   different register + penalty if there are different time-based effects. References combined by
   median.
6. **Calibration**: sweep (`tonematch calibrate`) and learning from Iteraciones with the "Aplicado"
   checkboxes. Stored per profile.
7. **Effects**: reverb (tail between notes → RT60), delay (autocorrelation of onsets), tremolo
   (volume) and chorus/vibrato (tuning of partials), measured inside sustained notes.
- Report v0.3, interface (curve, effects, warnings, confidence, calibration) and CLI.

### 4.2 Out of scope

- Specific models of each G1X Four amplifier (F0002).
- Recommendations with an LLM (F0004).
- Separating the guitar from a mix (F0003).
- Detecting the exact type of modulation effect (chorus vs flanger vs phaser) or its depth in pedal
  units.

### 4.3 Later (backlog)

- Delay with legato notes or together with a long reverb (see §13).
- Evaluation with real recordings from the user (pairs with known changes made on the pedal).
- Detecting more than one EQ suggestion in the first iteration when the second is just below the
  threshold (today it appears in the next take).

## 5. Requirements

| ID | requirement | type | priority |
|---|---|---|---|
| R-01 | There MUST be a known-answer evaluation that runs with `tonematch evaluate` and in the tests. | functional | Must |
| R-02 | The profile MUST include a normalized, volume-invariant 20-band curve, with uncertainty per band. | functional | Must |
| R-03 | With several references the median MUST be used, and their spread MUST be added to the uncertainty. | functional | Must |
| R-04 | EQ suggestions MUST come from a fit with knob models, and only if they exceed 2 standard errors and the minimum χ² improvement. | functional | Must |
| R-05 | What the knobs do not explain MUST be offered as graphic EQ only if it exceeds 3.5 σ. | functional | Should |
| R-06 | Saturation MUST be told apart from compression. | functional | Must |
| R-07 | Reverb, delay and modulation MUST be detected when the take allows it, and it MUST be explained when they could not be measured. | functional | Should |
| R-08 | Playing in another register MUST generate a warning and require more evidence for EQ. | functional | Must |
| R-09 | Calibration MUST be obtainable by sweep and learnable from successive takes, without learning if Gain/compressor/effects moved at the same time. | functional | Should |
| R-10 | The report MUST be strict JSON (no NaN/Infinity), version 0.3. | non-functional | Must |
| R-11 | 30 s of audio with 2 references in < 10 s. | non-functional | Should |
| R-12 | No new dependencies (only NumPy and SciPy). | non-functional | Must |

## 6. Scenarios and acceptance criteria

The evaluation cases are the scenarios (`evaluation/cases.py`); each one declares what must be
suggested, what is tolerated and what is not:

```
R-04 · eq_middle_up      GIVEN +6 dB of mids in the reference      THEN raise Middle (truth 40 pts, obtained 35)
R-04 · eq_combo          GIVEN +4.5 lows and −4.5 highs            THEN raise Bass and lower Treble, nothing else
R-03 · refs_disagree     GIVEN refs that agree on mids and disagree on highs THEN only Middle
R-06 · drive_up/down     GIVEN more/less clipping                  THEN Gain first, EQ marked "after Gain"
R-06 · compression       GIVEN a compressor in the reference       THEN Compressor, not Gain
R-07 · reverb_more       GIVEN 1.8 s reverb                        THEN Reverb, decay ≈ 1.9 s
R-07 · delay             GIVEN 375 ms delay (staccato)             THEN Delay ≈ 375 ms
R-07 · tremolo / chorus  GIVEN 5 Hz tremolo / 1 Hz chorus          THEN Modulation at 5.00 / 1.00 Hz
R-04 · same_tone_*       GIVEN same patch, another take/chords     THEN no suggestion
R-08 · same_tone_other_octave GIVEN one octave higher              THEN register warning and no EQ
R-10 · report            GIVEN a knob that was not selected        THEN its standard error is null, not Infinity
```

## 7. Solution design

```
audio ──▶ analysis/features.analyze()
            ├─ spectrum: 1/3 oct filters → dB per frame → median + noise (blocks and notes)
            ├─ pitch.yin → f0, register       ├─ harmonics → richness, inharmonicity
            ├─ dynamics → attack, sustain, range, tail (RT60), dry gaps, onsets
            └─ effects → onset autocorrelation; modulation in sustained notes
        ──▶ analysis/compare.compare(mine, refs)   (median, total σ, weights by register)
        ──▶ recommend/engine.recommend(diff, calibration)
            ├─ _drive (crest + sustain/inharmonicity) → Gain first
            ├─ _compressor (range + sustain, without clipping)
            ├─ eq_model.fit_eq (Huber + forward selection, σ ×1.5 if effects differ)
            ├─ _graphic_eq (residual > 3.5 σ)
            └─ _effects (reverb, delay, modulation) + notes on what cannot be measured
        ──▶ report.to_dict (v0.3, strict JSON)
```

`service.py` applies calibration learning before recommending when a `LearnInput` arrives (from the
web), and the CLI offers `calibrate`.

## 8. Contracts and data

### 8.1 Interface

| command or function | input | output | errors | consumer |
|---|---|---|---|---|
| `tonematch evaluate [--json F]` | — | Markdown table; code 1 if a scored case fails | — | contributor, CI |
| `tonematch calibrate --control C --take f=pos ×2+ [--profile P] [--calibration F]` | sweep | scale and saved file | code 2 | musician |
| `tonematch compare … [--calibration F] [--profile P] [--no-calibration]` | same as before | report v0.3 | same | musician |
| `tonematch serve [--calibration F] [--profile P]` | — | server | same | musician |
| `POST /api/compare`, `learn` field (optional, JSON) | `{previous_mine_curve[20], applied:[{control_id, points}], other_changes}` | report with `calibration.learned_now` | 400 "Datos de aprendizaje inválidos." (invalid learning data) | `app.js` |
| `service.compare_arrays(mine, refs, sr, calibration=, learn=)` | arrays | `ComparisonResult` | `AnalysisError` | evaluation, tests |

### 8.2 Data formats

| structure | change | version | compatibility |
|---|---|---|---|
| JSON report | + `curve`, `eq_fit`, `character`, `effects`, `calibration`, `warnings`, `notes`, `references`; `summary` + `distance_db`, `band_thresholds_db`, `explained_pct`; suggestions + `control_id`, `category`, `value`, `value_num`, `confidence`, `after_gain` | 0.3 | adds fields; `band_db`, `crest_db`, etc. remain; strict JSON |
| Calibration `~/.tonematch/calibration.json` | new: `profiles.<name>.{scales, observations, history}` | — | — |
| Browser history | + `distance_db`, `thresholds`, `mine_curve`, `moves`, `applied`, `id` | v1 (same key) | old takes are still shown |

### 8.3 Inputs and outputs

| input or output | location | format | volume |
|---|---|---|---|
| Calibration | `~/.tonematch/calibration.json` (or `--calibration`) | JSON, numbers only | < 20 KB |
| Evaluation results | console / `--json` | Markdown / JSON | < 50 KB |

## 9. Interface and user experience

- Informe: warnings at the top; KPIs (changes, tone distance, % correctable with knobs, start with);
  suggestions with confidence (high/medium/low); **difference curve** (reference − you ± uncertainty
  and, dotted, what the knobs correct); bands with their own threshold; character (saturation from
  crest, brightness, sustain); **effects** (reverb, delay, modulation) with notes on what cannot be
  measured; calibration line.
- Iteraciones: tone distance ("Distancia de tono") and what you marked as applied in each take.
- When you upload a take with the same references, if you marked EQ knobs as applied in the previous
  one, `learn` is sent and the calibration is updated.
- Meter scales (indicative): saturation from crest 20→3 dB; brightness 200 Hz–4 kHz log; sustain
  80→1 dB/s log.

## 10. Decisions

| # | decision | discarded alternative | why | who / when |
|---|---|---|---|---|
| 1 | Synthetic known-answer evaluation before touching the algorithm | tune "by eye" with real audio | without a known truth the error cannot be measured; real audio comes later (backlog) | author, 2026-10-31 |
| 2 | RBJ filters in the evaluation, different shapes in the model | same shapes in both | the evaluation includes model error, like a real amplifier | author |
| 3 | Median in dB per band | mean power | robust to loud notes and remains of other instruments | author |
| 4 | Noise = max(blocks, frames/√notes×0.5) | blocks only | blocks underestimated the variation between takes; 0.5 calibrated (RMS z = 0.97) | author |
| 5 | Forward selection + Huber | joint fit of 4 knobs | overlapping knobs gave errors of ±15 pts and nothing significant; v0.3: 3.3 pts | author |
| 6 | Threshold Δχ² = 5 | 4 or 6 | percentile ≈ 97 of the null distribution measured with 24 pairs of the same patch | author |
| 7 | Saturation from crest + sustain/inharmonicity | spectral flatness, harmonic richness | flatness failed with single notes; richness did not discriminate; the compressor raises the crest and clipping lowers it | author |
| 8 | Modulation only in sustained notes and from the tuning of partials | global envelope / bands | the riff's rhythm gave false positives; the chorus comb averages out inside each band | author |
| 9 | Different effects ⇒ σ ×1.5 and a warning to adjust the effect first | ignore | echoes and tails change the spectral median (false "raise Bass" with delay) | author |
| 10 | Do not force hard cases: known limitations documented | lower thresholds | lowering thresholds generated false positives | author |

## 11. AI / ML and audio heuristics

- **Components:** deterministic DSP + least squares (no trained models or LLM). Constants at the top of
  `recommend/engine.py`, `recommend/eq_model.py`, `analysis/spectrum.py`, `analysis/compare.py`.
- **Evaluation:** `tonematch evaluate` (12 s takes; 24 s in `eq_bass_down`). Result of v0.3 against
  v0.2 on the same cases:

| case | v0.2 | v0.3 | suggested (v0.3) |
|---|---|---|---|
| eq_middle_up | ✗ | ✓ | raise Middle 35 (truth 40) |
| eq_bass_down (24 s) | ✗ | ✓ | lower Bass 35 (40) |
| eq_treble_up | ✗ | ✓ | raise Treble 40 (40) |
| eq_presence_down | ✗ | ✓ | lower Presence 40 (40) |
| eq_combo | ✗ | ✓ | raise Bass 35, lower Treble 35 (30/30) |
| drive_up / drive_down / drive_up_chords | ✗ | ✓ | Gain ±20/30 |
| compression | ✗ | ✓ | Compressor |
| reverb_more | ✗ | ✓ | Reverb ≈ 1.9 s (1.8) |
| delay | ✗ | ✓ | Delay ≈ 375 ms (375) |
| tremolo / chorus | ✗ | ✓ | 5.00 Hz (5) / 1.00 Hz (1) |
| same_tone_other_take / _chords | ✓ | ✓ | nothing |
| same_tone_other_octave | ✗ | ✓ | nothing + register warning |
| refs_disagree | ✗ | ✓ | raise Middle 35 |
| **Total** | **3/17, 14 FP, 21.0 pts** | **17/17, 0 FP, 3.3 pts** | |

- **2026-12-23 ([B0001](../fixes/B0001-reverb-falsa-notas-cortas.md)):** a take is dry if it has at
  least 3 dry gaps (`MIN_DRY_GAPS`) and at least as many as tails. The `same_tone_staccato` case is
  added. Result: 18/18, 0 FP, 3.3 pts.
- **2026-12-24 ([B0003](../fixes/B0003-false-bass-separated.md)):** a guitar separated from a song adds
  uncertainty where the rest of the song is louder (`LEAK = 0.03`, `analysis/separated.py`). Four
  `song_*` cases are added, one of them as a known limit. Result: 21/21, 0 FP, 3.1 pts.
- **Uncertainty calibration:** 15 pairs of takes of the same patch (riff, chords, staccato): RMS of
  z = 0.97, |z| > 2 in 4.7% of the bands (expected 4.6%). Null distribution of Δχ² (24 pairs): median
  0.75, p90 2.7, p95 4.0, max 5.8 → threshold 5.
- **Knob calibration:** synthetic sweep with a true 2.5 dB/10 pts: estimated 2.25–2.74. Learning from
  two takes: 1.9 (bias from the shape difference; corrected with more observations).
- **Cost:** local CPU only; 2.6 s for 30 s + 2 references.
- **Reproducibility:** everything is deterministic (fixed seeds). `pytest` includes the full evaluation
  (`-m "not slow"` to skip it).

## 12. Security, rights and gear

- Calibration stores only numbers on the user's computer; never audio.
- The `learn` field is validated (length, ranges, known controls).
- The evaluation uses 100% synthetic audio.
- There is no network or writing to the pedal.

## 13. Risks, dependencies and open questions

| risk | impact | mitigation |
|---|---|---|
| The evaluation is synthetic: real audio (mixes, separation, mastering) may behave differently | high | backlog: real pairs with known changes; thresholds based on measured uncertainty, not fixed |
| Mastering with a limiter lowers the crest of the reference and may suggest more Gain | medium | the rule requires sustain or inharmonicity except for large differences; "medium" confidence |
| A −6 dB low shelf is not detected with 12 s (known limitation) | medium | recommend passages ≥ 20 s; it is detected with 24 s |
| Delay with legato notes or with a long reverb is not detected (known limitations) | medium | explanatory note; recommend a passage with pauses |
| Generic knob shapes | medium | calibration by sweep / learning; F0002 with shapes per amplifier |

**Open questions:**

1. What shapes do the G1X Four amplifier models use? — F0002.
2. Should the guided calibration sweep be offered in the interface? — author.

## 14. Implementation plan

| # | task | requirement(s) | estimate | actual |
|---|---|---|---|---|
| 1 | Synthesizer, effects, cases and v0.2 baseline | R-01 | 0.5 d | 0.5 d |
| 2 | Curve, noise, YIN, harmonics, dynamics, effects | R-02, R-06, R-07 | 1 d | 1 d |
| 3 | Comparison with uncertainty and register | R-03, R-08 | 0.5 d | 0.5 d |
| 4 | Model fitting, selection, Huber; threshold calibration | R-04, R-05 | 0.5 d | 1 d |
| 5 | Calibration (sweep and learning) | R-09 | 0.5 d | 0.5 d |
| 6 | Engine, report v0.3, service, CLI | R-10 | 0.5 d | 0.5 d |
| 7 | Interface and browser check | §9 | 0.5 d | 0.5 d |
| 8 | Tests and documentation | all | 0.5 d | 0.5 d |

## 15. Tests

| scenario | test | type | file |
|---|---|---|---|
| Full evaluation | `test_all_cases_pass` | evaluation (`slow`) | `tests/evaluation/test_evaluation.py` |
| Scoring rules | `test_scoring_rules` | unit | same |
| R-02 | `test_v2_profile_*`, `test_curve_does_not_depend_on_volume` | unit | `tests/analysis/test_features.py` |
| R-03, R-08 | `test_reference_disagreement_*`, `test_other_octave_*` | integration | `tests/analysis/test_compare.py` |
| YIN | `test_yin_*` | unit | `tests/analysis/test_pitch.py` |
| Dynamics, RT60 | `test_*` | integration | `tests/analysis/test_dynamics.py` |
| Delay, tremolo | `test_*` | integration | `tests/analysis/test_effects.py` |
| R-04, R-05 | `test_recovers_*`, `test_noise_alone_*`, `test_single_outlier_*` | unit | `tests/recommend/test_eq_model.py` |
| R-06, R-07 | `test_*` | unit | `tests/recommend/test_engine.py` |
| R-09 | `test_sweep_*`, `test_learning_*`, `test_save_and_load_*` | unit | `tests/recommend/test_calibration.py` |
| R-09, R-10 | `test_learning_updates_*`, strict JSON | integration | `tests/test_service.py` |
| Web `learn` | `test_learning_from_previous_take_*`, `test_invalid_learn_*` | integration | `tests/web/test_server.py` |
| CLI | `test_calibrate_*`, `test_compare_prints_report` | integration | `tests/test_cli.py` |
| Interface | flow of 3 takes (learning, effects) at 1280 and 390 px | manual | 2026-10-31, OK |

## 16. Outcome

- **Delivered:** much more precise and cautious suggestions, detection of effects (reverb, delay,
  tremolo, chorus), a curve that shows what the knobs fix and what they do not, and a calibration that
  learns from your gear. All of it measured: from 3/17 to 17/17 cases and no false positives.
- **Differences from the plan:** harmonic richness and brightness modulation did not discriminate and
  were replaced (crest + sustain; tuning of partials). The penalty for different effects and the
  analysis of the null distribution to set the threshold were added.
- **Technical debt:** no evaluation with real audio; three known limitations (§13).
- **Updated docs:** `README.md`, `CLAUDE.md`, `docs/README.md`, `docs/architecture.md`, ADR-0003, F0001,
  F0007.

## 17. History

| date | version | author | change |
|---|---|---|---|
| 2026-10-31 | 0.1 | p.bastian.2021@gmail.com | created from the improvement proposal |
| 2026-10-31 | 1.0 | p.bastian.2021@gmail.com | implemented; evaluation 17/17, 68 tests |
| 2026-12-23 | 1.1 | p.bastian.2021@gmail.com | B0001: false reverb with short notes; `same_tone_staccato` case, evaluation 18/18 |
| 2026-12-24 | 1.2 | patricioespinozaa | B0003: separated guitars; `song_*` cases, evaluation 21/21 |
