# F0013 — Compare from a song sheet

| field | value |
|---|---|
| **Status** | `implemented` |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-23 |
| **Modules** | `songs`, `web`, `service`, `report`, `cli` |
| **OpenSpec change** | [`compare-from-song-sheet`](../../openspec/changes/archive/2026-12-23-compare-from-song-sheet/proposal.md) |
| **Views** | [User Experience](../../openspec/changes/archive/2026-12-23-compare-from-song-sheet/design.md#user-experience) |
| **Issue** | [#17](https://github.com/patricioespinozaa/Tonematch/issues/17) |
| **PR** | [PR 30](https://github.com/patricioespinozaa/Tonematch/pull/30) |
| **Related** | F0002, F0007, F0011 |

## Summary

You choose the song and tonematch already knows your patch, so each suggestion says which
parameter to move and to what value. When a change works, you save it to the sheet and the next
session starts from there.

## Problem and evidence

The sheet (F0011) and the comparison (F0002) did not know about each other. To get exact values
the patch had to be typed again on every comparison, and the values that worked were lost when
the report was closed.

## Success metrics

| metric | today | target | how it is measured |
|---|---|---|---|
| Parameters typed by hand to compare a song with a sheet | all | 0 | manual flow |
| Applied changes that can be saved from the report | none | every change of a parameter in the sheet | `tests/songs/test_apply.py` |
| Sheets damaged by saving | — | 0 | tests of backup, repeated saving and reports from another song |

## Specification

- **Scope:** [`proposal.md`](../../openspec/changes/archive/2026-12-23-compare-from-song-sheet/proposal.md)
- **Requirements and scenarios:** [`song-sheet-comparison`](../../openspec/changes/archive/2026-12-23-compare-from-song-sheet/specs/song-sheet-comparison/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/archive/2026-12-23-compare-from-song-sheet/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/archive/2026-12-23-compare-from-song-sheet/tasks.md)

## Outcome

**Delivered:** `compare --song`, `tonematch song apply`, the starting point in the upload view and
"Guardar en la ficha" in the report. The JSON report is 0.5.

| metric | target | result |
|---|---|---|
| Parameters typed by hand to compare a song with a sheet | 0 | 0 |
| Applied changes that can be saved from the report | every change of a parameter in the sheet | met, except blocks repeated in the chain, which are listed as pending by hand |
| Sheets damaged by saving | 0 | 0 in the tests |

**Differences from the plan:** none in the scope. The code review found nine problems, all fixed;
the main one was that a typed patch could not be used once there was a sheet.

**Pending:** changes of one parameter have to be saved together. If one is saved first, the others
need a new comparison. It has not been tried with a real recording.

## History

| date | author | change |
|---|---|---|
| 2026-12-23 | patricioespinozaa | created |
| 2026-12-23 | patricioespinozaa | implemented |
