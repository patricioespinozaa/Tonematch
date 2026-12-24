# F0003 — Separate the guitar from a song

| field | value |
|---|---|
| **Status** | `implemented` |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-23 |
| **Modules** | separation · service · CLI |
| **OpenSpec change** | [`add-guitar-separation`](../../openspec/changes/archive/2026-12-23-add-guitar-separation/proposal.md) |
| **Views** | none |
| **Issue** | [#9](https://github.com/patricioespinozaa/Tonematch/issues/9) |
| **PR** | [#24](https://github.com/patricioespinozaa/Tonematch/pull/24) |
| **Related** | [F0001](F0001-comparacion-offline.md), [ADR-0005](../adr/ADR-0005-guitar-separation-model.md) |

## Summary

You can compare your recording with a full song. ToneMatch takes the guitar out of the song on your
computer, keeps it, and uses it as the reference.

## Problem and evidence

The reference must be an isolated guitar, so today the first step happens in another program
([#9](https://github.com/patricioespinozaa/Tonematch/issues/9)).

## Success metrics

| metric | today | target | how it is measured |
|---|---|---|---|
| programs needed to go from song to report | 2 | 1 | `tonematch compare --mix` |
| model runs for the same song | one per attempt | 1 | cache tests and a manual second run |

## Specification

- **Scope:** [`proposal.md`](../../openspec/changes/archive/2026-12-23-add-guitar-separation/proposal.md)
- **Requirements and scenarios:** [`spec.md`](../../openspec/changes/archive/2026-12-23-add-guitar-separation/specs/guitar-separation/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/archive/2026-12-23-add-guitar-separation/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/archive/2026-12-23-add-guitar-separation/tasks.md)

## Outcome

- **Delivered:** `tonematch compare --mix` and `tonematch separate`, with Demucs `htdemucs_6s` as an
  optional extra and a cache by content.
- **Differences from the plan:** songs have their own range options (`--mix-start`, `--mix-end`),
  and a range without guitar is an error. Both came from the code review and the test below.
- **Pending debt:** a test with a commercial recording and a real take, and the web interface.

### Evidence with the real weights

Demucs 4.1.0 on a 4-core CPU, 2026-12-23. The mixes have a sampled guitar (FluidR3 soundfont), bass
and drums at similar levels: 8 s without guitar, then 24 s with it. "Suggested" is what ToneMatch
asks to change between the original guitar and the separated one: ideally nothing.

| guitar | SDR | guitar vs song | suggested |
|---|---|---|---|
| clean electric | 13.0 dB | -5 to -6 dB | nothing |
| overdriven | 12.0 dB | -5 dB | Bass -40 |
| distorted | 9.2 dB | -6 dB | Bass -40 |
| steel-string acoustic | 4.5 dB | -7 to -14 dB | Bass +35, graphic EQ |

- **Without guitar**, the track stays 57 to 72 dB below the song in these mixes, 64 to 74 dB in
  the test song that comes with Demucs, and 38 dB in the worst case, the synthetic guitar of
  `evaluation/`, which the model does not recognize as a guitar.
- **Bass is the weak point:** three of the four guitars get a Bass change that they do not need, with high
  confidence. Fixed in [B0003](../fixes/B0003-false-bass-separated.md).
- **Time:** a 36 s song took 47 s, download included. The second run took 0.01 s.

## History

| date | author | change |
|---|---|---|
| 2026-12-23 | patricioespinozaa | created |
| 2026-12-23 | patricioespinozaa | implemented, tested with the real weights and archived |
| 2026-12-24 | patricioespinozaa | B0003: separated guitars add uncertainty, R-03 changed, R-10 and R-11 added |
