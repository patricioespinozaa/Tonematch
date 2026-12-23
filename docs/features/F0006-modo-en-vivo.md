# F0006 — Live mode

| field | value |
|---|---|
| **Status** | `implemented` |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-23 |
| **Modules** | `web`, `service`, `audio`, `analysis` |
| **OpenSpec change** | [`live-mode`](../../openspec/changes/archive/2026-12-23-live-mode/proposal.md) |
| **Views** | [User Experience](../../openspec/changes/archive/2026-12-23-live-mode/design.md#user-experience) |
| **Issue** | [#12](https://github.com/patricioespinozaa/Tonematch/issues/12) |
| **PR** | [PR 33](https://github.com/patricioespinozaa/Tonematch/pull/33) |
| **Related** | F0001, F0007, F0008, F0013 |

## Summary

You play and tonematch tells you, every two seconds, how far you are from the song and which knob
to move. You move it, press a button and see if you got closer, without recording files.

## Problem and evidence

Each attempt needed a recording, an export and an upload. The report asks to apply one or two
changes and compare again, and that loop is what people skip.

## Success metrics

| metric | today | target | how it is measured |
|---|---|---|---|
| Files to record per attempt | 1 | 0 | manual flow |
| Seconds of guitar until the first suggestion | the length of the take | ≤ 10 | `LIVE_NEEDED_S` |
| False suggestions with the same gear | — | 0 | synthetic takes, table in `design.md` |

## Specification

- **Scope:** [`proposal.md`](../../openspec/changes/archive/2026-12-23-live-mode/proposal.md)
- **Requirements and scenarios:** [`live-mode`](../../openspec/changes/archive/2026-12-23-live-mode/specs/live-mode/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/archive/2026-12-23-live-mode/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/archive/2026-12-23-live-mode/tasks.md)

## Outcome

**Delivered:** the "En vivo" view, which measures the noise of your gear, compares what you play and
keeps the previous distance after each change.

| metric | target | result |
|---|---|---|
| Files to record per attempt | 0 | 0 |
| Seconds of guitar until the first suggestion | ≤ 10 | 8, after 2 without playing |
| False suggestions with the same gear | 0 | 0 of 16 synthetic takes |

**Differences from the plan:** the code review showed that hum cannot be told from guitar by its
sound alone, so the view first measures two seconds without playing.

**Pending:** it was tried only with a simulated input. It has to be tried with a real audio interface.

## History

| date | author | change |
|---|---|---|
| 2026-12-23 | patricioespinozaa | created |
| 2026-12-23 | patricioespinozaa | implemented |
