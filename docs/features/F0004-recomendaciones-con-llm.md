# F0004 — Recommendations with an LLM

| field | value |
|---|---|
| **Status** | `implemented` (not tried with a real key) |
| **Author** | patricioespinozaa |
| **Created** | 2026-12-23 |
| **Modules** | `advise/`, `service.py`, `cli.py` |
| **OpenSpec change** | [`add-llm-advice`](../../openspec/changes/archive/2026-12-23-add-llm-advice/) |
| **Views** | none |
| **Issue** | [#10](https://github.com/patricioespinozaa/Tonematch/issues/10) |
| **PR** | [#25](https://github.com/patricioespinozaa/Tonematch/pull/25) |
| **Related** | F0002, F0011, [ADR-0002](../adr/ADR-0002-heuristica-antes-que-llm.md), [ADR-0006](../adr/ADR-0006-llm-asks-only-on-demand.md) |

## Summary

`tonematch advise` turns a comparison report into a short plan for the blocks in your pedal:
what to move first, to which value and what to listen for. An LLM writes it and ToneMatch
checks every step, so it cannot name a block that your pedal does not have.

## Problem and evidence

The report gives separate suggestions with their reason. It does not say how they act on each
other in a patch, and it does not use what the song sheet knows
([#10](https://github.com/patricioespinozaa/Tonematch/issues/10)).

## Success metrics

| metric | today | target | how it is measured |
|---|---|---|---|
| Steps shown that do not exist on the pedal | — | 0 | `tests/advise/test_check.py` |
| Steps discarded per plan | not measured | 1 in 10 or fewer | three real reports, with a key |
| The next take is closer after following the plan | not measured | 2 of 3 | tone distance before and after |

## Specification

- **Scope:** [`proposal.md`](../../openspec/changes/archive/2026-12-23-add-llm-advice/proposal.md)
- **Requirements and scenarios:** [`specs/`](../../openspec/specs/llm-advice/spec.md)
- **Design and decisions:** [`design.md`](../../openspec/changes/archive/2026-12-23-add-llm-advice/design.md)
- **Tasks and tests:** [`tasks.md`](../../openspec/changes/archive/2026-12-23-add-llm-advice/tasks.md)

## Outcome

- **Delivered:** the `advise` command, with `--dry-run` and an optional song sheet.
- **Evidence:** tests with simulated replies, and the real SDK against a local server.
- **Pending debt:** it has never been run against the real API. The quality of the advice, its
  cost and the acceptance of the request by the API are not verified.

## History

| date | author | change |
|---|---|---|
| 2026-12-23 | patricioespinozaa | created and implemented with simulated replies |
