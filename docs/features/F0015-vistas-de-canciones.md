# F0015 — Song views in the web interface

| field | value |
|---|---|
| **Status** | `in progress` |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-24 |
| **Modules** | `web`, `songs`, `service` |
| **OpenSpec change** | [`add-song-views`](../../openspec/changes/add-song-views/proposal.md) |
| **Views** | [User Experience](../../openspec/changes/add-song-views/design.md#user-experience) |
| **Issue** | [#34](https://github.com/patricioespinozaa/Tonematch/issues/34) |
| **PR** | pending |
| **Related** | F0007, F0011, F0013, F0016 |

## Summary

Your songs have their own place in the web interface. You find one by its pedal memory, copy the
amp knobs and the pedal chain at a glance, and compare from there. You can also add a song and
correct its sheet without the terminal.

## Problem and evidence

The web interface offers the sheets as a starting point but does not show their values. To set up
the amp and the pedal you need `tonematch song show`, and a sheet with errors sends you to
`tonematch song validate` and a text editor.

## Success metrics

| metric | today | target | how it is measured |
|---|---|---|---|
| Terminal commands to add, see and correct a sheet | 3 | 0 | manual flow |
| Clicks from the list to the upload view with that patch chosen | not possible | 2 | manual flow |
| Sheets damaged by an edit | — | 0 | tests of invalid text and of a file that changed |

## Specification

- **Scope:** [`proposal.md`](../../openspec/changes/add-song-views/proposal.md)
- **Requirements and scenarios:** [`song-views`](../../openspec/changes/add-song-views/specs/song-views/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/add-song-views/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/add-song-views/tasks.md)

## Outcome

Pending.

## History

| date | author | change |
|---|---|---|
| 2026-12-24 | patricioespinozaa | created |
