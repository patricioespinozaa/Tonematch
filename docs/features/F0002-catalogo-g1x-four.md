# F0002 — Zoom G1X Four catalog and suggestions with real parameters

| field | value |
|---|---|
| **Status** | `implemented` |
| **Type** | feature |
| **Author** | p.bastian.2021@gmail.com |
| **Reviewer** | self-review |
| **Created** | 2026-12-23 |
| **Last updated** | 2026-12-23 |
| **Document version** | 1.1 |
| **Module** | catalog · recommendations · CLI · web |
| **OpenSpec change** | N/A |
| **Issue** | — |
| **Branch / PR** | `claude/project-thread-bmp3zb` |
| **Related** | F0009 (engine), F0007 (web), F0011 and R0002 (PR 2: surveyed blocks and sheets), F0004 and F0005 (will use the catalog) |

## 0. Summary

Suggestions stop talking about generic knobs ("raise Gain ~20") and say which block and which
parameter of the G1X Four to move, with its real range ("NYC Muff · Sustain: 70 → 90"). For
that, the pedal catalog is completed with the 147 effects of the official list, and you can
state which blocks your patch has and the value of each one.

## 1. Context and problem

- **Problem:** the report suggests Gain, Bass, Middle, Treble and Presence on a 0–100 scale. The
  pedal does not have those knobs on their own: each block has its names (SUSTN, MID, PRSNC,
  Input1) and ranges (10–120, −10–10, 1–30). The musician translates by hand, and R0002 records
  two translations done backwards.
- **Current state:** `catalog/g1x_four.json` is a skeleton with one sample amp, and no code
  reads it.
- **Evidence:** R0002 §4.3 (PR 2) and the author's ToneLib Zoom screenshots.

## 2. Goal and success metrics

When it is done, the musician can state their patch and get each change with block, parameter,
current value and new value, always within the pedal's range.

| metric | current value | target | how it is measured |
|---|---|---|---|
| Effects from the official list in the catalog | 0 | 147/147 | `test_catalog_is_complete` |
| Suggestions with a target on the pedal, or the reason why not | 0% | 100% | `test_every_control_gets_a_target` |
| Correct cases in `tonematch evaluate` | 18/18 | 18/18, 0 false positives | `tonematch evaluate` |

## 3. Users

| user | what they need | what changes for them |
|---|---|---|
| Musician | to know what to turn on the pedal | real values per block |
| Contributor | to add or correct an effect | JSON validated by tests |
| System / LLM (F0004), sheets (F0011) | reliable names and ranges | a versioned catalog with doubtful data marked |

Depends on the gear: G1 FOUR / G1X FOUR with firmware 2.00.

## 4. Scope

### 4.1 Included

- Full catalog: category, parameters, ranges or options, and which generic control each
  parameter fulfills.
- Reading and validating the catalog, and reading the patch written as text.
- Translating each suggestion to real parameters, with or without a patch.
- `compare --patch`, the `catalog` command and the "Tu patch" field on the web.

### 4.2 Out of scope

- Reading the patch from the pedal (F0005) or from ToneLib files (rule 9).
- Converting reverb seconds or modulation Hz to pedal units: Zoom does not publish the
  equivalence.
- Changing what is suggested: the F0009 engine is not touched.
- Patch assembly rules (L-01 to L-06): they belong to F0011.

### 4.3 Later (backlog)

- Measure with the pedal the equivalence of Decay (s) and Rate (Hz).
- DSP and memory use per effect, to warn when a patch does not fit.
- EQ shapes per amp model (today they are generic, F0009).

## 5. Requirements

| ID | requirement | type | priority |
|---|---|---|---|
| R-01 | The catalog MUST contain the 147 effects of the official list, with the name, range or options of each parameter. | functional | Must |
| R-02 | All unconfirmed data MUST carry `unconfirmed` with the reason. | functional | Must |
| R-03 | A malformed catalog MUST fail on load, with the path of the data. | functional | Must |
| R-04 | The patch MUST be writable as `Block: Param=value, … > Block`, with the pedal's or ToneLib's names, case-insensitive. | functional | Must |
| R-05 | An unknown block or parameter, or an out-of-range value, MUST give a clear error that suggests the similar name. | functional | Must |
| R-06 | With a patch, EQ and Gain MUST go to the block that has that control (amp before drive), in its range and without exceeding the limit. | functional | Must |
| R-07 | If the control works backwards (MdCut), the direction MUST be inverted. | functional | Must |
| R-08 | If the patch does not have the control, it MUST say so and offer the real amp or a graphic EQ. | functional | Must |
| R-09 | Delay MUST be given in ms in a block whose range allows it. | functional | Must |
| R-10 | Without a patch, it MUST name the real parameter and a possible block, without making up current values. | functional | Must |
| R-11 | It MUST NOT convert to units that Zoom does not publish; a trial step is given and stated as such. | functional | Must |
| R-12 | Calibration learning MUST NOT use moves that do not equal the generic points. | functional | Must |
| R-13 | The report goes up to `report_version` 0.4. | non-functional | Must |
| R-14 | No new dependencies or network. | non-functional | Must |

## 6. Scenarios and acceptance criteria

```
R-06 · Scenario: gain in a drive
  GIVEN the patch "NYC Muff: Sustain=70 > ZNR" and the suggestion Gain +20
  WHEN  it is translated
  THEN  it says NYC Muff · Sustain: 70 → 90

R-06 · Scenario: range other than 0–100
  GIVEN FD B-MAN (Bass 10–120) at 60 and the suggestion Bass +30
  WHEN  it is translated
  THEN  the new value is 93 (30% of a travel of 110)

R-06 · Scenario: limit
  GIVEN MS 800 with Gain=95 and the suggestion Gain +20
  WHEN  it is translated
  THEN  it says 95 → 100 and warns that it reaches the limit

R-07 · Scenario: MdCut
  GIVEN HG THRTTL with MdCut=46 and the suggestion Middle +20
  WHEN  it is translated
  THEN  it lowers MdCut to 26

R-08 · Scenario: patch without mids
  GIVEN the patch "NYC Muff > ZNR" and the suggestion Middle +30
  WHEN  it is translated
  THEN  it says the patch has no Middle, and to move it on the amp or add Gt GEQ7

R-09 · Scenario: the time does not fit
  GIVEN SlapBackD (maximum 300 ms) and a measured delay of 375 ms
  WHEN  it is translated
  THEN  it proposes AnalogDly with Time 375 ms

R-05 · Scenario: typo
  GIVEN --patch "NYC Muf"
  WHEN  I run compare
  THEN  it exits with code 2 and asks "¿Quisiste decir NYC Muff?" (did you mean)

R-10 · Scenario: no patch
  GIVEN no patch and the suggestion Middle +30
  WHEN  it is translated
  THEN  it says MID of the amp block, +30, without a current value
```

## 7. Solution design

```
cli.py / web ─ patch text ─▶ service.py
                                   ├─▶ catalog/loader.py  JSON → Catalog (validates)
                                   ├─▶ catalog/patch.py   text → blocks with values
                                   ├─▶ recommend/engine.py   ToneDiff → Suggestion   (unchanged)
                                   └─▶ recommend/device.py   Suggestion + patch → DeviceTarget
```

- `recommend/device.py` is pure: it receives the catalog already loaded (rule 2).
- `catalog/` reads and validates its data, but does not decide.
- **Points → parameter:** the generic points are a percentage of the travel:
  `delta = points / 100 × (max − min)`.
- Suggestions are applied in order on a copy of the patch: the second one starts from the value
  the first one left.

## 8. Contracts and data

### 8.1 Interface

| command or function | input | output | errors |
|---|---|---|---|
| `tonematch compare … --patch TEXT` | chain in order | changes with real parameters | 2: invalid patch |
| `tonematch catalog [effect or category]` | — | effects, parameters and ranges | 2: does not exist |
| `POST /api/compare`, `patch` field | same text | report 0.4 | 400: invalid patch |
| `run_comparison(…, patch=)` | text or `None` | `ComparisonResult.targets` | `PatchError` |

### 8.2 Data formats

| structure | change | version | compatibility |
|---|---|---|---|
| JSON report | `suggestions[].device` and `device` at the root | 0.4 | only adds fields |
| Catalog | new shape | `catalog_version` 1.0 | nobody read the previous one |

`suggestions[].device`: `status` (`in_patch` · `to_add` · `not_in_patch` · `no_patch`), `block`,
`changes` (`param`, `label`, `from`, `to`, `delta`, `range`, `unit`), `text` and `learn_points`.

### 8.3 Inputs and outputs

The catalog ships with the package. The web remembers the patch text in the browser
(`localStorage`), not on the server.

## 9. Interface and user experience

```
$ tonematch compare --mine mia.wav --reference ref.wav \
    --patch "NYC Muff: Sustain=70, Tone=58 > ZNR > FD Spring: Mix=12"

1. **Subir Gain** ~20 puntos [confianza alta]. …
   - En el pedal: NYC Muff · Sustain: 70 → 90
```

On the web, "Tu patch" is an optional field in Subir; a typo is shown in the same error card.

## 10. Decisions

| # | decision | discarded alternative | why | who / when |
|---|---|---|---|---|
| 1 | Translate after the engine | put the catalog inside `engine.py` | the F0009 evaluation stays valid | author, 2026-12-23 |
| 2 | The pedal's name as `id`; ToneLib's as `label` only if seen in a screenshot | expand every abbreviation | do not make up names. Common expansions (Volume, Attack) are accepted when writing the patch | author, 2026-12-23 |
| 3 | Amp before drive for Gain | first in the chain | R0002: the TS Drive in front of an amp uses low Gain, as a boost | author, 2026-12-23 |
| 4 | Tone is not used as Treble | map it as approximate | in a fuzz it also moves the low end; the amp or an EQ correct better | author, 2026-12-23 |
| 5 | Blocks to add: the ones not marked ★ | Chorus, Gt GEQ | the ★ ones must be installed and may not fit (R0002) | author, 2026-12-23 |
| 6 | Cut of UK 30A and MATCH30 left unmapped | treat it as inverse Presence | the official list does not state the direction | author, 2026-12-23 |

## 11. AI / ML and audio heuristics

The engine does not change. New heuristic: a trial step of 20% of the travel for Decay, Mix and
compressor (`TRIAL_STEP` in `recommend/device.py`), because there is no published equivalence.
`tonematch evaluate` must stay at 18/18.

## 12. Security, rights and gear

- Names and ranges only; no descriptive text or image from Zoom or ToneLib.
- Nothing is written to the pedal. No ToneLib formats are read.
- The patch text is shown in the UI with `textContent`.

## 13. Risks, dependencies and open questions

**Catalog sources**

| data | source | confidence |
|---|---|---|
| Names, ranges and options | *Effect Types and Parameters* for G1 FOUR / G1X FOUR (Zoom, 2019), read as text extracted from the PDF | high |
| Parameters of 16 blocks and their names in ToneLib | the author's screenshots, firmware 2.00 | high |
| That firmware 2.00 did not change effects | Zoom's version history: only LOOPER and RHYTHM | high |
| ★ mark (`guitar_lab`: must be installed) | deduced from the position of the star in the text; matches the screenshots | medium |

**Unconfirmed** (marked in the JSON):

1. SlapBackD · SubDv: the options cannot be read in the text (musical figures).
2. Dual DLY · TimeA and TimeB: the end synchronized to the tempo ("♩ x 6").
3. TheVibe: the sources disagree on whether it is ★.
4. Overdrive, BitCrush and DynaDelay: Zoom published them between December 2025 and April 2026.
   They are not in the official list, so they appear without parameters in `newer_effects` and are
   not used in the suggestions.

| risk | impact | mitigation |
|---|---|---|
| Transcription error in a range | medium | `unconfirmed`, shape tests and the `catalog` command to check against the pedal |
| The trial step is inaudible or excessive | low | it is stated to be a trial; the next take corrects it |
| Conflict in `docs/README.md` with PR 2 | low | both touch the F0002 row; this PR's stays |

**Open questions:** points 1 to 4, which are answered by looking at the pedal or ToneLib —
author.

## 14. Implementation plan

| # | task | requirement(s) | estimate | actual |
|---|---|---|---|---|
| 1 | JSON catalog and loading with validation | R-01, R-02, R-03 | 0.5 d | done |
| 2 | Reading the patch | R-04, R-05 | 0.25 d | done |
| 3 | `recommend/device.py` | R-06 to R-12 | 0.5 d | done |
| 4 | Service, report 0.4 and CLI | R-13 | 0.25 d | done |
| 5 | Web | R-04, R-12 | 0.25 d | done |
| 6 | Tests and documentation | all | 0.25 d | done |

The six tasks were done in a single session on 2026-12-23; the time of each one was not measured.

## 15. Tests

| scenario | test | type | file |
|---|---|---|---|
| R-01, R-02, R-03 | `test_catalog_*`, `test_unconfirmed_*`, `test_malformed_*` | unit | `tests/catalog/test_loader.py` |
| R-04, R-05 | `test_*` | unit | `tests/catalog/test_patch.py` |
| R-06 to R-12 | `test_*` | unit | `tests/recommend/test_device.py` |
| R-13 | `test_report_includes_device` | integration | `tests/test_service.py` |
| R-05 in the CLI, `catalog` | `test_compare_with_patch`, `test_catalog_command` | integration | `tests/test_cli.py` |
| R-04 and R-05 on the web | `test_patch_*` | integration | `tests/web/test_server.py` |
| No regression | `test_all_cases_pass` | evaluation (`slow`) | `tests/evaluation/test_evaluation.py` |
| Interface | typo, report with patch, remembered patch and learning, at 1280 and 390 px | manual | 2026-12-23, OK |

## 16. Outcome

- **Delivered:** the catalog with the 147 effects of the official list, and suggestions that give
  block, parameter and new value when you state your patch. Without a patch, they name the real
  parameter without making up values.
- **Evaluation:** 18/18 cases, 0 false positives and a mean EQ error of 3.3 points, same as
  before: the engine did not change what it suggests.
- **Differences from the plan:** `value_db` was added to the graphic EQ suggestion, which only
  carried the dB inside the text.
- **Technical debt:** the four unconfirmed items in §13; the catalog has not been checked effect by
  effect against the pedal.
- **Updated docs:** `README.md`, `CLAUDE.md`, `docs/README.md`, `docs/architecture.md`.

## 17. History

| date | version | author | change |
|---|---|---|---|
| 2026-12-23 | 0.1 | p.bastian.2021@gmail.com | created |
| 2026-12-23 | 1.0 | p.bastian.2021@gmail.com | implemented; evaluation 17/17 |
| 2026-12-23 | 1.1 | p.bastian.2021@gmail.com | merged with `main` (B0001); evaluation 18/18 |
