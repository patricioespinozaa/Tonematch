# F0008 — Listen to both takes and choose the range on the waveform

| field | value |
|---|---|
| **Status** | `implemented` |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-23 |
| **Modules** | `web`, `service` |
| **OpenSpec change** | [`add-ab-playback`](../../openspec/changes/archive/2026-12-23-add-ab-playback/) |
| **Views** | Subir view, with the `Waveform`, `Transport` and `Segmented` components of the ToneMatch design system |
| **Issue** | [#13](https://github.com/patricioespinozaa/Tonematch/issues/13) |
| **PR** | [#28](https://github.com/patricioespinozaa/Tonematch/pull/28) |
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

- **Scope:** [`proposal.md`](../../openspec/changes/archive/2026-12-23-add-ab-playback/proposal.md)
- **Requirements and scenarios:** [`take-playback`](../../openspec/changes/archive/2026-12-23-add-ab-playback/specs/take-playback/spec.md) and
  [`range-selection`](../../openspec/changes/archive/2026-12-23-add-ab-playback/specs/range-selection/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/archive/2026-12-23-add-ab-playback/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/archive/2026-12-23-add-ab-playback/tasks.md)

## Outcome

- **Delivered:** the Subir view plays both sides, switches between them while they sound without losing the
  place in the passage, matches their volume and lets the user mark the range on the waveform, with the
  keyboard or by typing. Each reference has its own range, also in `POST /api/compare` (`ref_segments`).
- **Differences from the plan:** choosing another reference while one is playing continues with the new one,
  because that is how two covers are compared by ear.
- **Evidence:** `tests/web/test_range_js.py`, `tests/web/test_player_js.py`, `tests/web/test_server.py` and
  `tests/test_service.py`. `tonematch evaluate`: 18 of 18 cases correct, with no false positives, as before.
  Manual check in headless Chromium at 1280 and 390 px with synthetic takes: every scenario of the specs
  except those below, no script errors, no horizontal scrolling, controls of 44 px or more.
- **Pending:** a check by ear on real equipment, dragging with a finger on a phone, and Safari and Firefox.
  Zoom for whole songs stays in the backlog.

## History

| date | author | change |
|---|---|---|
| 2026-12-23 | patricioespinozaa | created |
| 2026-12-23 | patricioespinozaa | implemented; two rounds of code review |
