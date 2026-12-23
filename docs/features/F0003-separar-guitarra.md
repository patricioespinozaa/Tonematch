# F0003 — Separate the guitar from a song

| field | value |
|---|---|
| **Status** | `in progress` |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-23 |
| **Modules** | separation · service · CLI |
| **OpenSpec change** | [`add-guitar-separation`](../../openspec/changes/add-guitar-separation/proposal.md) |
| **Views** | none |
| **Issue** | [#9](https://github.com/patricioespinozaa/Tonematch/issues/9) |
| **PR** | pending |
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
| programs needed to go from song to report | 2 | 1 | `tonematch compare --song` |
| model runs for the same song | one per attempt | 1 | cache tests and a manual second run |

## Specification

- **Scope:** [`proposal.md`](../../openspec/changes/add-guitar-separation/proposal.md)
- **Requirements and scenarios:** [`spec.md`](../../openspec/changes/add-guitar-separation/specs/guitar-separation/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/add-guitar-separation/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/add-guitar-separation/tasks.md)

## Outcome

Pending.

## History

| date | author | change |
|---|---|---|
| 2026-12-23 | patricioespinozaa | created |
