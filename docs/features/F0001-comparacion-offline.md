# F0001 — Offline tone comparison with adjustment suggestions

| field | value |
|---|---|
| **Status** | `implemented`; the heuristics in §11 were replaced by F0009 (v0.3) |
| **Type** | feature |
| **Author** | p.bastian.2021@gmail.com |
| **Reviewer** | self-review |
| **Created** | 2026-10-30 |
| **Last updated** | 2026-10-30 |
| **Document version** | 0.1 |
| **Module** | audio · analysis · recommendations · CLI |
| **OpenSpec change** | N/A (first change, before adopting OpenSpec) |
| **Issue** | — |
| **Branch / PR** | — |
| **Related** | ADR-0001, ADR-0002, `docs/architecture.md`, F0002 (catalog), F0003 (separation) |

## 0. Summary

I record my guitar playing a passage of a song, give that audio and the original guitar (or
covers) to `tonematch`, and it tells me which knobs to move and in what order (Gain, Bass,
Middle, Treble, Presence, compressor) to get closer to that sound. I repeat record → compare
→ adjust until it sounds alike.

## 1. Context and problem

- **Problem:** today I ask Claude for a setup "from memory" for each song. There is no way to
  verify whether my sound resembles the original, or to know what to change next.
- **Current state:** manual adjustment in ToneLib-Zoom guided by text.
- **Evidence:** initial project conversation; live comparison was discarded because of its
  complexity (ADR-0001).

## 2. Goal and success metrics

When it is done, the musician can compare their own file with one or more references and get
an ordered list of adjustments, without an internet connection, in under 10 s per 30 s
passage.

| metric | current value | target | how it is measured |
|---|---|---|---|
| Mean spectral distance (mean \|dB\| of bands) after 3 iterations | not measured | reduce ≥ 50% from the initial one | `band_db` in the JSON report at each iteration |
| Analysis time (30 s of audio) | < 1 s with synthetic audio | < 10 s | time `tonematch compare` |
| Suggestions the user considers right | not measured | ≥ 70% | manual log in section 11 |

## 3. Users

| user | what they need | what changes for them |
|---|---|---|
| Musician with a G1X Four | to know which knob to move to sound like a song | gets a prioritized list instead of guessing |
| Contributor | to understand and tune the heuristics | rules in a single file, with tests |
| System / LLM (future, F0004) | stable numeric data | versioned JSON report |

It depends on how the user records: ideally direct (pedal output to an interface), not with a
phone microphone in front of the speaker.

## 4. Scope

### 4.1 Included

- Loading WAV/FLAC/OGG (and MP3 if libsndfile supports it), mono, resampling to 44.1 kHz,
  trimming by seconds.
- Tone profile: 5 bands, centroid, spectral flatness, crest factor.
- Comparison against one reference or the average of several.
- Prioritized suggestions about generic controls.
- Report in Markdown (console) and JSON.

### 4.2 Out of scope

- Isolating the guitar from a full mix: the user provides the reference already isolated
  (Moises, Demucs by hand). Automated in F0003.
- Concrete parameter names of the G1X Four: F0002.
- Writing to the pedal: F0005.
- Live or real-time analysis.
- Aligning the passages automatically: `--start/--end` is used.

### 4.3 Later (backlog)

- Reverb and delay detection (decay tail): needs passages with silences; hard with separated
  tracks.
- Modulation detection (chorus, flanger, phaser).
- Explanation and concrete values with an LLM: F0004.

## 5. Requirements

| ID | requirement | type | priority |
|---|---|---|---|
| R-01 | The system MUST load an audio file and convert it to mono at 44.1 kHz. | functional | Must |
| R-02 | The system MUST reject missing files, silence or passages under 0.5 s with a clear message. | functional | Must |
| R-03 | The tone profile MUST NOT depend on the volume of the recording. | functional | Must |
| R-04 | The system MUST compute the difference per band as `reference − mine` in dB. | functional | Must |
| R-05 | The system MUST average several references into a single target. | functional | Should |
| R-06 | The system MUST suggest adjustments ordered by priority, with Gain first when saturation differs. | functional | Must |
| R-07 | The system MUST NOT suggest changes when every difference is below the threshold. | functional | Must |
| R-08 | The system MUST be able to save the report as JSON with `report_version`. | functional | Must |
| R-09 | The analysis MUST work without an internet connection. | non-functional | Must |
| R-10 | A 30 s passage MUST be analyzed in under 10 s on an ordinary laptop. | non-functional | Should |

## 6. Scenarios and acceptance criteria

The messages are quoted in Spanish, as the user sees them.

```
R-02 · Scenario: missing file
  GIVEN a path that does not exist
  WHEN  I run tonematch compare --mine nope.wav --reference x.wav
  THEN  I see "Error: No existe el archivo: nope.wav" and the exit code is 2

R-02 · Scenario: silence
  GIVEN 2 s of audio made of zeros
  WHEN  it is analyzed
  THEN  AnalysisError is raised

R-03 · Scenario: same audio at a different volume
  GIVEN a signal and the same signal at 0.1x
  WHEN  both are analyzed
  THEN  the levels per band differ by less than 0.01 dB

R-04 · Scenario: brighter reference
  GIVEN my dark recording and a bright reference
  WHEN  I compare them
  THEN  band_db["high_mid"] > 0 and centroid_ratio > 1

R-06 · Scenario: missing mids
  GIVEN a difference of +4.5 dB in "mid" and nothing else
  WHEN  I ask for suggestions
  THEN  I get only one: raise Middle ~30 points

R-06 · Scenario: different saturation and different EQ
  GIVEN flatness x0.5 and +15 dB in "high_mid"
  WHEN  I ask for suggestions
  THEN  the first is to lower Gain and the second to raise Treble

R-07 · Scenario: tones already alike
  GIVEN band differences under 2 dB and similar flatness/crest
  WHEN  I ask for suggestions
  THEN  the list is empty and the report says so
```

## 7. Solution design

```
tonematch compare --mine mine.wav --reference ref1.wav [ref2.wav…]
   │
   ├─ audio/io.py        load_audio()        → mono, 44.1 kHz, trimmed
   ├─ analysis/features  analyze()           → ToneProfile (per file)
   ├─ analysis/compare   average_profiles()  → single target
   │                     compare()           → ToneDiff (reference − mine)
   ├─ recommend/engine   recommend()         → ordered [Suggestion] (F0009)
   └─ report.py          to_markdown / to_json
```

- Windows of 4096 samples (≈ 93 ms) with a hop of 1024; frames 45 dB below the loudest one are
  ignored so that silences do not bias the spectrum.
- Levels per band relative to the total energy between 80 Hz and 10 kHz: the recording volume
  has no influence (R-03).
- No heavy work: everything is NumPy in memory.

## 8. Contracts and data

### 8.1 Interface

| command or function | input | output | errors | consumer |
|---|---|---|---|---|
| `tonematch analyze FILE [--start] [--end]` | path | ToneProfile as JSON on the console | code 2 + message | musician |
| `tonematch compare --mine F --reference F… [--start --end --ref-start --ref-end --json OUT]` | paths | Markdown report; optional JSON | code 2 + message | musician, F0004 |
| `analyze(samples, sr)` | mono ndarray | `ToneProfile` | `AnalysisError` | code |
| `compare(mine, ref)` | 2 × `ToneProfile` | `ToneDiff` | — | code |
| `suggest(diff)` | `ToneDiff` | `list[Suggestion]` | — | code |

### 8.2 Data formats

| structure | change | version | compatibility |
|---|---|---|---|
| JSON report (`sources`, `mine`, `reference`, `diff`, `suggestions`) | new | `report_version: "0.1"` | — |

### 8.3 Inputs and outputs

| input or output | location | format | volume |
|---|---|---|---|
| My recording | local file (`samples/`, ignored by git) | WAV/FLAC/OGG/MP3 | typically 10–60 s |
| References | local file | same, isolated guitar | 1–5 files |
| Report | console / `.json` file | Markdown / JSON | < 10 KB |

## 9. Interface and user experience

- Console output, in Spanish, with a table of differences and a numbered list of changes. Each
  suggestion includes control, direction, approximate points and reason.
- It always closes with a reminder to apply one or two changes and compare again.
- Errors: one `Error: …` line on stderr and exit code 2.

## 10. Decisions

| # | decision | discarded alternative | why | who / when |
|---|---|---|---|---|
| 1 | Compare files, not live audio | real-time capture | much simpler and enough for the record-adjust cycle (ADR-0001) | author, 2026-10-30 |
| 2 | Explainable rule heuristics | trained model / LLM directly | there is no data to train on; rules can be tested and calibrated (ADR-0002) | author, 2026-10-30 |
| 3 | Generic controls (Bass, Middle…) instead of G1X Four parameters | map straight to the pedal | decouples the analysis from the gear; the mapping arrives with F0002 | author, 2026-10-30 |
| 4 | Gain always first | order only by size of the difference | distortion changes the whole spectrum; equalizing before it is wasted work | author, 2026-10-30 |
| 5 | `soundfile` with `scipy` as a fallback for WAV | librosa only | fewer dependencies; librosa can be added if needed | author, 2026-10-30 |

## 11. AI / ML and audio heuristics

- **Component:** rules in `recommend/rules.py` (removed on 2026-12-23; replaced by
  `recommend/engine.py`, F0009).
- **Version:** constants at the top of the file (`BAND_THRESHOLD_DB = 2.0`,
  `DB_PER_KNOB_STEP = 1.5`, `CREST_THRESHOLD_DB = 2.0`, `FLATNESS_UP = 1.3`). Any change is
  recorded in this document's history.
- **Evaluation:** pending. Plan: 5 songs; for each one record the passage, apply the
  suggestions over 3 iterations and record `band_db` in each (table below).
- **Cost:** local CPU only, no external calls.
- **Reproducibility:** the synthetic tests pin the behavior; the real evaluation is recorded
  here with date, guitar and patch.

| song | guitar / pickup | iteration | mean \|dB\| | does it sound closer? |
|---|---|---|---|---|
| — | — | — | — | — |

## 12. Security, rights and gear

- Reference tracks are copyrighted audio: they live in `samples/` (ignored by git) and are not
  uploaded to any service.
- There is no network, secrets or writing to the pedal in this feature.
- Tests use 100% synthetic signals (`tests/conftest.py`).

## 13. Risks, dependencies and open questions

| risk | impact | mitigation |
|---|---|---|
| Spectral flatness does not detect saturation with single notes (exact harmonics only) | medium | use passages with chords; documented in the tests; evaluate another metric in F0001 v0.2 |
| Remains of other instruments in the separated track bias the bands | high | average several references; choose passages where the guitar leads |
| The dB → knob points conversion depends on each modeled amp | medium | treat it as a guide until the catalog exists (F0002) |
| Recording with a phone microphone adds the color of the speaker and the room | medium | recommend recording direct in the README |
| Differences in the record's mix/mastering | medium | limit expectations: get closer, not clone |

**Dependencies:** none for the MVP. To evaluate: real recordings from the user.

**Open questions:**

1. Which saturation metric works best with real audio (flatness, odd-harmonic energy, crest)?
   — author
2. Should bands be weighted by the guitar's range in the passage? — author

## 14. Implementation plan

| # | task | requirement(s) | estimate | actual |
|---|---|---|---|---|
| 1 | Repo structure, docs and templates | — | 0.5 d | 0.5 d |
| 2 | Audio loading (`audio/io.py`) | R-01, R-02 | 0.5 d | done |
| 3 | Tone profile (`analysis/features.py`) + tests | R-02, R-03 | 0.5 d | done |
| 4 | Comparison and averaging + tests | R-04, R-05 | 0.5 d | done |
| 5 | Suggestion rules + tests | R-06, R-07 | 0.5 d | done |
| 6 | Report and CLI | R-08 | 0.5 d | done |
| 7 | First evaluation with 5 real songs | R-10, metrics | 1 d | |
| 8 | Calibrate thresholds and update section 11 | R-06 | 0.5 d | |

## 15. Tests

| scenario | test | type | file |
|---|---|---|---|
| R-02 silence | `test_silence_is_rejected` | unit | `tests/analysis/test_features.py` |
| R-02 stereo | `test_stereo_is_rejected` | unit | `tests/analysis/test_features.py` |
| R-03 volume | `test_levels_do_not_depend_on_volume` | unit | `tests/analysis/test_features.py` |
| R-04 brightness | `test_brighter_reference_gives_positive_treble_diff` | unit | `tests/analysis/test_compare.py` |
| R-05 average | `test_average_*` | unit | `tests/analysis/test_compare.py` |
| R-06 mids | `test_eq_suggestion_with_points_and_reason` | unit | `tests/recommend/test_engine.py` |
| R-06 Gain first | `test_clipping_and_sustain_means_more_gain_first` | unit | `tests/recommend/test_engine.py` |
| R-07 threshold | `test_nothing_to_change`; `test_noise_alone_*` | unit | `tests/recommend/test_engine.py`; `tests/recommend/test_eq_model.py` |
| Full flow | `test_all_cases_pass` | evaluation | `tests/evaluation/test_evaluation.py` |
| R-02 missing file | manual CLI | manual | — |
| Real metrics | table in section 11 | evaluation | this document |

## 16. Outcome

Pending.

## 17. History

| date | version | author | change |
|---|---|---|---|
| 2026-10-30 | 0.1 | p.bastian.2021@gmail.com | created; working skeleton with 15 tests |
| 2026-10-30 | 0.2 | p.bastian.2021@gmail.com | JSON report v0.2 (`summary`); reasons with decimal comma and readable band names (F0007) |
| 2026-10-31 | 0.3 | p.bastian.2021@gmail.com | the rule heuristics are replaced by F0009; this version gets 3/17 in the new evaluation |
| 2026-12-23 | 0.4 | p.bastian.2021@gmail.com | `recommend/rules.py` and `tests/recommend/test_rules.py` are removed, unused since F0009; R-06 and R-07 are covered by the F0009 tests |
