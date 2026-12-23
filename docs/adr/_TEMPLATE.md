# ADR template — tonematch

An ADR (Architecture Decision Record) records a decision that affects the whole project
or changes a rule in `CLAUDE.md`. Decisions local to a feature go in the `design.md` of
its OpenSpec change.

**How to use it:** copy to `docs/adr/ADR-NNNN-short-title.md` and add the row to the index
in `docs/README.md`. An accepted ADR is not rewritten: if the decision changes, create a
new one and mark the old one as "replaced by".

---

# ADR-NNNN — Decision title

| field | value |
|---|---|
| **Status** | `proposed` · `accepted` · `rejected` · `replaced by ADR-NNNN` |
| **Date** | YYYY-MM-DD |
| **Author** | GitHub user |
| **Origin** | FNNNN, BNNNN, ANNNN or conversation |

## Context

What situation forces a decision, with the relevant facts.

## Decision

What is decided, stated affirmatively ("We use…", "We do not…").

## Alternatives considered

| alternative | for | against |
|---|---|---|

## Consequences

- **Positive:** …
- **Negative / costs:** …
- **What to update:** `CLAUDE.md`, `docs/architecture.md`, affected features.
