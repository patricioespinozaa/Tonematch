# F0016 — Redesign the comparison views

| field | value |
|---|---|
| **Status** | `implemented` |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-24 |
| **Modules** | `web` |
| **OpenSpec change** | [`redesign-comparison-views`](../../openspec/changes/archive/2026-12-24-redesign-comparison-views/proposal.md) |
| **Views** | [User Experience](../../openspec/changes/archive/2026-12-24-redesign-comparison-views/design.md#user-experience) |
| **Issue** | [#35](https://github.com/patricioespinozaa/Tonematch/issues/35) |
| **PR** | [PR 39](https://github.com/patricioespinozaa/Tonematch/pull/39) |
| **Related** | F0004, F0006, F0007, F0008, F0013 |

## Summary

The report opens with the knob to move and leaves the detail folded. One color means "te falta" and
another "te sobra" in every view, and on a phone everything can be read without moving the page
sideways.

## Problem and evidence

A review of the current views at 1280 px and 390 px, before the redesign, found:

- four indicators before the first change, two of them repeated in the list below;
- amber for both what is missing and what is in excess;
- rows for effects that were not measured;
- on a phone, a report of 4,283 px, labels of the curve that cannot be read, file names cut, and a
  table of bands with no value in sight.

## Success metrics

| metric | today | target | how it is measured |
|---|---|---|---|
| Height of the report at 390 px | 4,283 px | under 3,200 px | browser, same kind of report |
| Values of the table of bands in sight at 390 px, three takes | 0 | 15 | browser |
| Meanings of the amber in the difference per band | 2 | 1 | browser |

## Specification

- **Scope:** [`proposal.md`](../../openspec/changes/archive/2026-12-24-redesign-comparison-views/proposal.md)
- **Requirements and scenarios:** [`comparison-views`](../../openspec/changes/archive/2026-12-24-redesign-comparison-views/specs/comparison-views/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/archive/2026-12-24-redesign-comparison-views/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/archive/2026-12-24-redesign-comparison-views/tasks.md)

## Outcome

**Delivered:** the report opens with the knob to move and folds the detail; amber and blue say which
way to move in every view; Iteraciones says if you are closer and what each change did; the
navigation separates sections from steps.

| metric | target | result |
|---|---|---|
| Height of the report at 390 px | under 3,200 px | 2,879 px, against 4,232 px of the previous version with the same two-change report |
| Values of the table of bands in sight at 390 px, three takes | 15 | 15 |
| Meanings of the amber in the difference per band | 1 | 1 |

**Differences from the plan:** none in the scope. The design did not include the live mode, listening
and the range, or the song sheets: `design.md` says where each one went.

**Pending:** the engine orders the EQ before a different delay or reverb, although its own warning says
to adjust the effect first. The title follows the order of the engine.

## History

| date | author | change |
|---|---|---|
| 2026-12-24 | patricioespinozaa | created |
| 2026-12-24 | patricioespinozaa | implemented |
