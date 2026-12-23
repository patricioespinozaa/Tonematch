# Feature record template

A feature record says what a feature is for and what happened to it. The
requirements, design and tasks live in its OpenSpec change, so this document
links to them instead of repeating them. See [`workflow.md`](../workflow.md).

**How to use it**

- Copy everything below the line to `docs/features/FNNNN-short-name.md`. The
  number is the highest `F` in the [index](../README.md) plus one, counting the
  reserved ones. Add the row to the index in the same PR.
- Delete the guidance text as you fill in each section.
- Records up to F0012 follow the previous template, with 17 numbered sections.
  They stay as they are.

---

# FNNNN — Feature title

| field | value |
|---|---|
| **Status** | `draft` · `in progress` · `implemented` · `discarded` · `replaced by FNNNN` |
| **Author** | GitHub user |
| **Created** | YYYY-MM-DD |
| **Modules** | packages in `src/tonematch/` |
| **OpenSpec change** | [`<name>`](../../openspec/changes/) |
| **Views** | link to the design, or "none" |
| **Issue** | link |
| **PR** | link |
| **Related** | features, ADRs, fixes, research |

## Summary

Two to four lines without jargon: what changes for the guitar player and why. It
must make sense on its own.

## Problem and evidence

What happens today, to whom, and where that comes from: a recording, an issue, a
metric, a user comment.

## Success metrics

| metric | today | target | how it is measured |
|---|---|---|---|

## Specification

- **Scope:** `proposal.md`
- **Requirements and scenarios:** `specs/`
- **Design and decisions:** `design.md`
- **Tasks and tests:** `tasks.md`

Turn each item into a link. Archiving moves the change to
`openspec/changes/archive/<date>-<name>/`, so update the links then.

## Outcome

Complete it when the feature closes:

- **Delivered:** three to five lines, ready for a changelog.
- **Differences from the plan**, and why.
- **Evidence:** test output, `tonematch evaluate` result, screenshots.
- **Pending debt.**

## History

| date | author | change |
|---|---|---|
| YYYY-MM-DD | GitHub user | created |
