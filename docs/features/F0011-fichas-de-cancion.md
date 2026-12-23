# F0011 — Song sheets: save, validate and repeat the setup of a song

| field | value |
|---|---|
| **Status** | `implemented` |
| **Type** | feature |
| **Author** | p.bastian.2021@gmail.com |
| **Reviewer** | self-review |
| **Created** | 2026-12-23 |
| **Last updated** | 2026-12-23 |
| **Document version** | 1.0 |
| **Module** | catalog · CLI · cross-cutting (`songs/`) |
| **OpenSpec change** | [`openspec/changes/archive/2026-12-23-add-song-sheets/`](../../openspec/changes/archive/2026-12-23-add-song-sheets/proposal.md) |
| **Issue** | [#15](https://github.com/patricioespinozaa/Tonematch/issues/15) |
| **Branch / PR** | `feat/F0011-song-sheets`, [PR 22](https://github.com/patricioespinozaa/Tonematch/pull/22) (proposal: [PR 2](https://github.com/patricioespinozaa/Tonematch/pull/2)) |
| **Related** | R0002 (origin), F0002 (catalog), F0012 (practice), F0013 (reserved: the sheet as the starting point of the comparison), `docs/architecture.md` |

> The requirements, design and tasks live in the OpenSpec change while it is in progress. This
> document keeps the record of the feature.

## 0. Summary

A **song sheet** saves in a file how to sound like a song with your gear: tuning, tempo, amplifier
knobs, the patch chain with each parameter, fine adjustments and sources. tonematch creates the sheet
from a template, validates it and warns about known assembly mistakes (two amp stages, misplaced gate,
two modulations). Adding a new song then means filling in a sheet, not starting from scratch.

## 1. Context and problem

- **Problem:** song setups live in screenshots, notes and conversations. The amp does not store presets,
  and the pedal patch does not say where each value came from or what to touch if it sounds wrong. Moving
  to another song repeats the same mistakes.
- **Current state:** tonematch compares takes (F0009) and suggests knobs, but has nowhere to save the
  setup of a song or a starting point for the comparison.
- **Evidence:** R0002. Six songs set up by hand, with two parameter suggestions backwards (Comp Attack,
  MdCut) and three recurring problems (noise from stacking gain, misplaced gate, an effect that does not
  fit in memory).

## 2. Goal and success metrics

When it is done, the musician can create, validate and look up one sheet per song from the CLI, and the
six songs of R0002 exist as example sheets that pass validation.

| metric | current value | target | how it is measured |
|---|---|---|---|
| Valid example sheets | 0 | 6/6 | `tonematch song validate examples/songs/*.json` |
| Assembly rules with a positive and a negative test | 0 | 5/5 (L-01 to L-05) | `pytest tests/songs/test_lint.py` |
| Time to create a new sheet from the template | — | ≤ 15 min | manual test with a new song |
| New dependencies | — | 0 | `pyproject.toml` |

## 3. Users

| user | what they need | what changes for them |
|---|---|---|
| Musician | to save and repeat the setup of each song | one sheet per song, with warnings when they build something that usually sounds bad |
| Contributor | a stable format to add songs or rules | versioned schema, rules as pure functions with their test |
| System / LLM (F0004) | context of the current setup | can receive the sheet (JSON) along with the report, without audio |

Depends on the gear: the block names are those of the G1X Four; the real amp is free-form (its controls
are stored as name-value pairs).

## 4. Scope

See [`proposal.md`](../../openspec/changes/archive/2026-12-23-add-song-sheets/proposal.md#what-changes).

## 5. Requirements

See [`song-sheets`](../../openspec/changes/archive/2026-12-23-add-song-sheets/specs/song-sheets/spec.md) and [`song-sheet-checks`](../../openspec/changes/archive/2026-12-23-add-song-sheets/specs/song-sheet-checks/spec.md). Each requirement keeps its R-NN identifier.

## 6. Scenarios and acceptance criteria

See the scenarios of each requirement in the same files as section 5.

## 7. Solution design

See [Architecture](../../openspec/changes/archive/2026-12-23-add-song-sheets/design.md#architecture) in `design.md`.

## 8. Contracts and data

See [Contracts and Data](../../openspec/changes/archive/2026-12-23-add-song-sheets/design.md#contracts-and-data) in `design.md`.

## 9. Interface and user experience

See [User Experience](../../openspec/changes/archive/2026-12-23-add-song-sheets/design.md#user-experience) in `design.md`.

## 10. Decisions

See [Decisions](../../openspec/changes/archive/2026-12-23-add-song-sheets/design.md#decisions) in `design.md`.

## 11. AI / ML and audio heuristics

See [Audio and Heuristics](../../openspec/changes/archive/2026-12-23-add-song-sheets/design.md#audio-and-heuristics) in `design.md`.

## 12. Security, rights and gear

See [Security, Rights and Gear](../../openspec/changes/archive/2026-12-23-add-song-sheets/design.md#security-rights-and-gear) in `design.md`.

## 13. Risks, dependencies and open questions

See [Risks / Trade-offs](../../openspec/changes/archive/2026-12-23-add-song-sheets/design.md#risks--trade-offs) in `design.md`.

## 14. Implementation plan

See [`tasks.md`](../../openspec/changes/archive/2026-12-23-add-song-sheets/tasks.md). Progress is marked there.

## 15. Tests

Each task in [`tasks.md`](../../openspec/changes/archive/2026-12-23-add-song-sheets/tasks.md) states the test or manual check that verifies it.

## 16. Outcome

**Delivered:** the sheet format 1.0, the `song new | list | show | validate` commands, the rules
L-01 to L-07 and the six example sheets in `examples/songs/`.

| metric | target | result |
|---|---|---|
| Valid example sheets | 6/6 | 6/6, without warnings |
| Assembly rules with a positive and a negative test | 5/5 | 6/6 (L-01 to L-05 and L-07) |
| Time to create a new sheet | ≤ 15 min | not measured: it needs the musician |
| New dependencies | 0 | 0 |

**Differences from the plan**

- The role of each block comes from the F0002 catalog, which reached `main` first. There is no
  `songs/blocks.py`.
- L-07 is new: it checks parameter names and values against the catalog. It found a wrong value in
  the original notes for Loser (VinFLNGR Resonance at 15; the pedal accepts up to 10). The example
  uses 10.
- Where the notes gave a range, such as Sustain 30-35, the example uses a value inside it.

**Pending:** measure the time to create a sheet, and the web views, which are not in the scope.

## 17. History

| date | version | author | change |
|---|---|---|---|
| 2026-12-23 | 0.1 | p.bastian.2021@gmail.com | created from R0002 |
| 2026-12-23 | 0.2 | p.bastian.2021@gmail.com | requirements, design and tasks move to the OpenSpec change; this document stays as the record |
| 2026-12-23 | 1.0 | patricioespinozaa | implemented; roles and ranges come from the catalog, and L-07 is added |
