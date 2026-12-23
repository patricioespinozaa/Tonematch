# F0010 — Evaluation with real recordings

| field | value |
|---|---|
| **Status** | `in progress`: protocol ready, the recordings are missing |
| **Type** | research |
| **Author** | p.bastian.2021@gmail.com |
| **Reviewer** | self-review |
| **Created** | 2026-12-23 |
| **Last updated** | 2026-12-23 |
| **Document version** | 0.2 |
| **Module** | evaluation |
| **OpenSpec change** | N/A |
| **Issue** | [#14](https://github.com/patricioespinozaa/Tonematch/issues/14) |
| **Branch / PR** | `claude/project-thread-gz11ar` |
| **Related** | F0009 §13 (the risk that motivates this), F0001 §11 (table per song), ADR-0003, [recording guide](F0010-guia-de-grabacion.md), [take list](F0010-tomas.csv) |

## 0. Summary

Pairs of takes are recorded with the Zoom G1X Four where we know which knob or effect changed,
and we check whether tonematch finds it. So far everything was validated with synthetic audio.

## 1. Context and problem

- **Problem:** we do not know whether the suggestions are right with a real guitar and pedal.
  F0009 §13 marks it as a high risk.
- **Current state:** 17/17 cases in `tonematch evaluate`, with one fixed seed per take. The
  table in F0001 §11 is still empty.
- **Evidence:** the synthetic rehearsal in §11.

## 2. Goal and success metrics

When it is done, we know which real changes tonematch detects, which it does not, and how many
suggestions are superfluous.

| metric | current value | target | how it is measured |
|---|---|---|---|
| Scored pairs that are correct | not measured | ≥ 70% (the one in F0001 §2) | §11 |
| Suggestions in pairs without changes (3 pairs) | not measured | 0 | §11 |
| Known limits that also happen with real audio | not measured | reported, no target | §11 |

## 3. Users

| user | what they need | what changes for them |
|---|---|---|
| Musician | to know how far to trust the suggestions | results with their own gear |
| Contributor | real cases to guide improvements | a table of hits and misses |

Depends on the gear: G1X Four, a guitar and an audio interface.

## 4. Scope

### 4.1 Included

- Recording guide and list of 18 takes.
- Comparison of the pairs and a record of hits and misses in §11.

### 4.2 Out of scope

- Changing `analysis/` or `recommend/` based on the results: each correction goes in its own
  document.
- Uploading the recordings to the repository.

### 4.3 Later (backlog)

- The table per song in F0001 §11 (5 songs, 3 iterations). It needs isolated reference guitars
  and is best done once the failures of this test are known.
- A command that runs the take list, if the test is repeated.

## 5. Requirements

| ID | requirement | type | priority |
|---|---|---|---|
| R-01 | Each pair MUST differ in a single known change, except the delay + reverb limit pair. | functional | Must |
| R-02 | Each pattern MUST include two takes of the base patch, to measure false positives. | functional | Must |
| R-03 | The three limits documented in F0009 MUST be tested and reported separately. | functional | Must |
| R-04 | The recordings MUST NOT enter the repository. | non-functional | Must |

## 6. Scenarios and acceptance criteria

```
R-01 · GIVEN riff_base_1 and riff_middle_90     WHEN compared    THEN it suggests raising Middle
R-02 · GIVEN riff_base_1 and riff_base_2        WHEN compared    THEN it suggests nothing
R-03 · GIVEN riff_base_1 and riff_bass_10, 12 s WHEN compared    THEN the result is reported as a limit
R-04 · GIVEN the recordings in samples/         WHEN git status runs THEN they do not appear
```

## 7. Solution design

- "Mine" is always `<pattern>_base_1` and the reference is the take with the change. That way
  the expected result matches the change made.
- `tonematch compare --json --no-calibration` is used: the default scales, without learning
  between pairs.
- **Hit:** the expected control appears, in the expected direction and without forbidden
  suggestions. The same extras are tolerated as in the equivalent case of
  `evaluation/cases.py`.
- The size in points is noted but not scored: we do not know how many dB each MS 800 knob
  moves. Reverb seconds and modulation Hz are not scored either, because the pedal does not show
  them in those units. Delay time is compared (375 ms).

## 8. Contracts and data

No changes to the CLI or the report. The take list is a CSV with `archivo` (file), `patron`
(pattern), `control`, `valor_base` (base value), `valor_toma` (take value), `esperado`
(expected), `limite_conocido` (known limit) and `notas` (notes). `esperado` is empty in the
`base_1` takes, which are the starting point of the other pairs.

## 9. Interface and user experience

N/A: there are no visible changes in the program.

## 10. Decisions

| # | decision | discarded alternative | why | who / when |
|---|---|---|---|---|
| 1 | Takes of at least 30 s | 12 s, like the evaluation | a Bass change is not always detected with 12 s | author, 2026-12-23 |
| 2 | Changes of 40 points (50 in Gain) | small changes | with the default scale they equal 6 dB, the size of the synthetic cases | author, 2026-12-23 |
| 3 | Play each take again | reprocess a single performance | the variation between takes is part of what we want to measure | author, 2026-12-23 |
| 4 | Repeat the base patch at the end of each block | a single base take | measures false positives and detects whether something moved during the session | author, 2026-12-23 |

## 11. AI / ML and audio heuristics

### Results with real audio

Pending: there are no recordings yet.

| pair (against `base_1`) | expected | suggested | hit? |
|---|---|---|---|
| — | — | — | — |

### Synthetic rehearsal of the protocol (2026-12-23)

Pairs of the **same** patch with new seeds, 8 per cell. The correct result is no suggestion.

| pattern | 12 s | 20 s | 30 s |
|---|---|---|---|
| riff | 0/8 with suggestions | 0/8 | 0/8 |
| short notes | 4/8 | 6/8 | 7/8 |
| long notes | 0/8 | 0/8 | 0/8 |

With short notes of 20 and 30 s, almost all the false suggestions are about reverb.
`analyze_dynamics` computes the tail with only 3 notes that have one, even if the same take has
30 dry gaps. The longer the take, the easier it is to collect those 3. `tonematch evaluate` does
not show it because it uses a single seed and has no case of short notes without changes.

18 synthetic 30 s WAV files with the names in the list were also run through
`tonematch compare`. The 6 `riff` pairs, the 3 long-note pairs and `corto_base_2` gave the
expected result. In the short notes with changes, the false reverb of the base take made
`corto_reverb_on` suggest **lowering** Reverb, and made `corto_comp_on` and `corto_delay_375` add
a superfluous reverb suggestion. The two limit pairs with delay failed, as expected; Bass with
12 s was detected.

The false reverb was fixed in [B0001](../fixes/B0001-reverb-falsa-notas-cortas.md): with short
notes 3/8, 1/8 and 1/8 remain, none about reverb. The table above predates that fix.

## 12. Security, rights and gear

- The riff is made up, so there are no third-party rights.
- The recordings live in `samples/` or in the project files.
- Nothing is written to the pedal by software.

## 13. Risks, dependencies and open questions

| risk | impact | mitigation |
|---|---|---|
| False reverb with short notes (§11) | high | fixed in B0001 with synthetic audio; `corto_base_2` checks it with real audio |
| Clipping in the interface, which looks like more Gain | high | level set with the loudest take |
| The metronome leaks into the recording | medium | headphones, without the pedal's rhythms |
| A single guitar and a single simulated amp | medium | the results are valid for that gear |

**Dependencies:** the recordings, made by the musician.

## 14. Implementation plan

| # | task | requirement(s) | estimate | actual |
|---|---|---|---|---|
| 1 | Guide, take list and synthetic rehearsal | R-01 to R-03 | 0.5 d | done |
| 2 | Record the 18 takes | R-01, R-02 | 0.5 d | |
| 3 | Compare the pairs and complete §11 | R-03 | 0.5 d | |

## 15. Tests

| scenario | test | type | file |
|---|---|---|---|
| R-01, R-02, R-03 | table in §11 | evaluation | this document |
| R-04 | `git status` with WAV files in `samples/` | manual | — |

## 16. Outcome

Pending.

## 17. History

| date | version | author | change |
|---|---|---|---|
| 2026-12-23 | 0.1 | p.bastian.2021@gmail.com | created: protocol, guide and synthetic rehearsal |
| 2026-12-23 | 0.2 | p.bastian.2021@gmail.com | false reverb fixed in B0001 |
