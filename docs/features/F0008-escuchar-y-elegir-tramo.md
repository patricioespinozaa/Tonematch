# F0008 — Listen to both takes and choose the range on the waveform

| field | value |
|---|---|
| **Status** | `in progress` |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-23 |
| **Modules** | `web`, `service` |
| **OpenSpec change** | [`add-ab-playback`](../../openspec/changes/add-ab-playback/) |
| **Views** | Subir view, with the `Waveform`, `Transport` and `Segmented` components of the ToneMatch design system |
| **Issue** | [#13](https://github.com/patricioespinozaa/Tonematch/issues/13) |
| **PR** | — |
| **Related** | F0007 (the view it extends), F0009 (needs the same passage on both sides) |

## Summary

Before comparing, the guitar player hears their recording and the reference in the browser, switches between
them without losing their place, and marks on the waveform the passage to compare. Each reference has its own
passage, because it starts at a different second in the original and in each cover.

## Problem and evidence

The user had to find the passage in another program and type its seconds. One range applied to all the
references, so with two or more it was only right if all of them started at the same second. Issue
[#13](https://github.com/patricioespinozaa/Tonematch/issues/13) and the backlog of F0007 (§4.3 and §13) ask for it.

## Success metrics

| metric | today | target | how it is measured |
|---|---|---|---|
| Programs needed to choose the passage | 2 | 1 | browser check |
| References with their own range | no | yes | `test_each_reference_is_analyzed_on_its_own_segment` |
| New dependencies | — | 0 | `pyproject.toml` |
| Works at 390 px without horizontal scrolling | — | yes | browser check |

## Specification

- **Scope:** [`proposal.md`](../../openspec/changes/add-ab-playback/proposal.md)
- **Requirements and scenarios:** [`take-playback`](../../openspec/changes/add-ab-playback/specs/take-playback/spec.md) and
  [`range-selection`](../../openspec/changes/add-ab-playback/specs/range-selection/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/add-ab-playback/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/add-ab-playback/tasks.md)

## Outcome

Pending.

## History

| date | author | change |
|---|---|---|
| 2026-12-23 | patricioespinozaa | created |
