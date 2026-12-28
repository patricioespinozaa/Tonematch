# F0014 — A guitar that follows the tab

| field | value |
|---|---|
| **Status** | `implemented` |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-24 |
| **Modules** | web |
| **OpenSpec change** | [`add-practice-fretboard`](../../openspec/changes/archive/2026-12-24-add-practice-fretboard/proposal.md) (step 1) and [`add-3d-guitar`](../../openspec/changes/archive/2026-12-24-add-3d-guitar/proposal.md) (step 2) |
| **Views** | Practicar, with the Fretboard component of the design system |
| **Issue** | [#21](https://github.com/patricioespinozaa/Tonematch/issues/21) |
| **PR** | [PR 38](https://github.com/patricioespinozaa/Tonematch/pull/38) (step 1) and [PR 40](https://github.com/patricioespinozaa/Tonematch/pull/40) (step 2) |
| **Related** | F0012, [ADR-0007](../adr/ADR-0007-three-js-served-locally.md) |

## Summary

While a tab plays, a neck shows where to put the hand: which strings and frets sound now and
which ones come next. The player no longer has to translate the numbers of the tab to the guitar.

## Problem and evidence

A tab says which string and fret to play, but the player has to find them on the neck while
reading, counting and muting. Requested by the project owner in issue #21.

## Success metrics

| metric | today | target | how it is measured |
|---|---|---|---|
| Steps where the fretboard and the lit notes of the tab differ | — | 0 | playback in Chromium, compared on each frame |
| Frames where it covers the measure that plays, at 1280 × 800 and 390 × 844 px | — | 0 | the same playback |
| New dependencies | — | 0 | `pyproject.toml`, no build |

## Specification

- **Scope:** [`proposal.md`](../../openspec/changes/archive/2026-12-24-add-practice-fretboard/proposal.md)
- **Requirements and scenarios:** [`practice-fretboard`](../../openspec/specs/practice-fretboard/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/archive/2026-12-24-add-practice-fretboard/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/archive/2026-12-24-add-practice-fretboard/tasks.md)

## Outcome

**Step 1, 2D fretboard**

- **Delivered:** a fretboard under the tab lights up what sounds and outlines what comes next, at
  any tempo and in any repetition. It stays in view while the tab scrolls and can be hidden.
- **Differences from the plan:** none.
- **Evidence:** in Chromium at 1280 × 800 and 390 × 844 px, 12 s of playback of
  `examples/tabs/tecnicas.json` with a six-string chord, without differences from the tab and without covering the measure.
- **Pending debt:** not tried on a real phone, in Firefox or in Safari.

**Step 2, 3D guitar**

- **Delivered:** a model of the owner's Ibanez GRX120SP, built with code from its published
  measurements and from photos that are not in the repository. It shows the same notes as the 2D
  fretboard, on the neck or on the whole guitar. It loads only when chosen and works offline.
- **Differences from the plan:** none.
- **Evidence:** the owner recognized the model and asked to show the tuners up, which was done. In
  Chromium at 1280 × 800 and 390 × 844 px: no horizontal scrolling, the neck never covered the measure
  that played, nothing drawn in 2.5 s of pause, and the 2D fretboard and a message without WebGL.
- **Pending debt:** not tried on a real phone, in Firefox or in Safari. The depth of the body and the
  tilt of the headstock are assumed. The belly cut on the back is missing.

## History

| date | author | change |
|---|---|---|
| 2026-12-24 | patricioespinozaa | created; step 1 implemented |
| 2026-12-24 | patricioespinozaa | step 2 implemented |
