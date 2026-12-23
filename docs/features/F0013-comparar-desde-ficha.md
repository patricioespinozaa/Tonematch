# F0013 — Compare from a song sheet

| field | value |
|---|---|
| **Status** | `in progress` |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-23 |
| **Modules** | `songs`, `web`, `service`, `report`, `cli` |
| **OpenSpec change** | [`compare-from-song-sheet`](../../openspec/changes/compare-from-song-sheet/proposal.md) |
| **Views** | [User Experience](../../openspec/changes/compare-from-song-sheet/design.md#user-experience) |
| **Issue** | [#17](https://github.com/patricioespinozaa/Tonematch/issues/17) |
| **PR** | pending |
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

- **Scope:** [`proposal.md`](../../openspec/changes/compare-from-song-sheet/proposal.md)
- **Requirements and scenarios:** [`song-sheet-comparison`](../../openspec/changes/compare-from-song-sheet/specs/song-sheet-comparison/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/compare-from-song-sheet/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/compare-from-song-sheet/tasks.md)

## Outcome

Pending.

## History

| date | author | change |
|---|---|---|
| 2026-12-23 | patricioespinozaa | created |
