# F0012 — Tab practice: see the tab, count the rhythm and repeat sections with a metronome

| field | value |
|---|---|
| **Status** | `implemented` |
| **Type** | feature |
| **Author** | p.bastian.2021@gmail.com |
| **Reviewer** | self-review |
| **Created** | 2026-12-23 |
| **Last updated** | 2026-12-23 |
| **Document version** | 1.0 |
| **Module** | web · CLI · `tabs/` |
| **OpenSpec change** | [`openspec/changes/archive/2026-12-23-add-tab-practice/`](../../openspec/changes/archive/2026-12-23-add-tab-practice/proposal.md) |
| **Issue** | [#16](https://github.com/patricioespinozaa/Tonematch/issues/16) |
| **Branch / PR** | [PR 2](https://github.com/patricioespinozaa/Tonematch/pull/2) |
| **Related** | R0002 §4.4 (origin), F0011 (the sheet can link its tab), F0007 (local web interface), `docs/architecture.md` |

> The current requirements are in `openspec/specs/`; the design and tasks, in the archived
> OpenSpec change. This document keeps the record of the feature.

## 0. Summary

A **Practicar** (practice) view in `tonematch serve` draws the tablature of a song, moves a cursor to the
beat of a metronome, shows what to count on each note ("1 e y a") and lets you repeat a measure or a
section, go note by note and lower the tempo. The musician loads the tab from their computer: it never
enters the repository or leaves their computer.

## 1. Context and problem

- **Problem:** with the tone already set up, the hard part is playing it: reading eighth- and
  sixteenth-note beams, knowing which notes are palm muted, counting the gallop and not getting lost in the
  silent measures. Tab sites limit slow speed and looping to paid plans.
- **Current state:** tonematch has nothing for practicing. The web interface (F0007) only compares takes.
- **Evidence:** R0002 §4.4. A handmade prototype for *Delusions of Saviour* (39 measures, two guitars in the
  intro, tempo and time-signature changes) answered the rhythm questions that written explanations did not.

## 2. Goal and success metrics

When it is done, the musician can load a tab in the format of `design.md` and practice it in the browser,
with adjustable tempo, looping and navigation, without an internet connection and without the tab leaving
their computer.

| metric | current value | target | how it is measured |
|---|---|---|---|
| Load time of a 40-measure tab | — | < 1 s | manual test |
| Offset between the click and the cursor | — | imperceptible (< 30 ms) | manual test with headphones |
| New dependencies | — | 0 | `pyproject.toml`, no build |
| Works at 390 px wide without horizontal scrolling | — | yes | browser test |
| Valid example tabs | 0 | 2 (synthetic) | `tonematch tab validate` |

## 3. Users

| user | what they need | what changes for them |
|---|---|---|
| Musician | to learn a part measure by measure, at the tempo they can manage | loads their tab and practices with loop, cursor and count |
| Contributor | a stable tab format that can be validated | versioned schema with a Python validator and tests |

Depends on the gear: nothing from the pedal. Only a browser with Web Audio.

## 4. Scope

See [`proposal.md`](../../openspec/changes/archive/2026-12-23-add-tab-practice/proposal.md#what-changes).

## 5. Requirements

See [`tab-format`](../../openspec/specs/tab-format/spec.md) and [`tab-practice`](../../openspec/specs/tab-practice/spec.md). Each requirement keeps its R-NN identifier.

## 6. Scenarios and acceptance criteria

See the scenarios of each requirement in the same files as section 5.

## 7. Solution design

See [Architecture](../../openspec/changes/archive/2026-12-23-add-tab-practice/design.md#architecture) in `design.md`.

## 8. Contracts and data

See [Contracts and Data](../../openspec/changes/archive/2026-12-23-add-tab-practice/design.md#contracts-and-data) in `design.md`.

## 9. Interface and user experience

See [User Experience](../../openspec/changes/archive/2026-12-23-add-tab-practice/design.md#user-experience) in `design.md`.

## 10. Decisions

See [Decisions](../../openspec/changes/archive/2026-12-23-add-tab-practice/design.md#decisions) in `design.md`.

## 11. AI / ML and audio heuristics

See [Audio and Heuristics](../../openspec/changes/archive/2026-12-23-add-tab-practice/design.md#audio-and-heuristics) in `design.md`.

## 12. Security, rights and gear

See [Security, Rights and Gear](../../openspec/changes/archive/2026-12-23-add-tab-practice/design.md#security-rights-and-gear) in `design.md`.

## 13. Risks, dependencies and open questions

See [Risks / Trade-offs](../../openspec/changes/archive/2026-12-23-add-tab-practice/design.md#risks--trade-offs) in `design.md`.

## 14. Implementation plan

See [`tasks.md`](../../openspec/changes/archive/2026-12-23-add-tab-practice/tasks.md). Progress is marked there.

## 15. Tests

Each task in [`tasks.md`](../../openspec/changes/archive/2026-12-23-add-tab-practice/tasks.md) states the test or manual check that verifies it.

## 16. Outcome

Built as designed, with the changes in decisions 6 and 10 to 13 of `design.md`.

| metric | target | result |
|---|---|---|
| Load time of a 40-measure tab | < 1 s | 0.02 to 0.05 s in Chromium |
| Offset between the click and the cursor | < 30 ms | both follow the audio clock; **not yet checked by ear with headphones** |
| New dependencies | 0 | 0 |
| Works at 390 px wide without horizontal scrolling | yes | yes, with one measure per row and controls of 44 px or more |
| Valid example tabs | 2 | 2 |

Checked in Chromium at 1280 and 390 px: each scenario of `tab-practice`, the times at which
the sounds are scheduled (a 2/4 measure at 68 with base 85 and the control at 60 gives
clicks 1.25 s apart, which is 48 BPM), and that no request carries the tab.

Pending on real gear: the sound and the offset with headphones, a phone and Firefox or Safari.

## 17. History

| date | version | author | change |
|---|---|---|---|
| 2026-12-23 | 0.1 | p.bastian.2021@gmail.com | created from R0002 and the practice prototype |
| 2026-12-23 | 0.2 | p.bastian.2021@gmail.com | requirements, design and tasks move to the OpenSpec change; this document stays as the record |
| 2026-12-23 | 1.0 | p.bastian.2021@gmail.com | implemented; the change is archived and its requirements move to `openspec/specs/` |
