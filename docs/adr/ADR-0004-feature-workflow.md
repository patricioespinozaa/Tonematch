# ADR-0004 — One workflow for every feature, checked in CI

| field | value |
|---|---|
| **Status** | `accepted` |
| **Date** | 2026-12-23 |
| **Author** | patricioespinozaa |
| **Origin** | project conversation |

## Context

The project already had OpenSpec, a design system, `ruff` and CI, but nothing
tied them together. OpenSpec was optional in the feature template, `CLAUDE.md`
did not mention the design system or code review, there were no issues, branch
and PR names followed no pattern, and the layer rules depended on
whoever read them. All documentation was in Spanish.

## Decision

1. Every feature follows [`docs/workflow.md`](../workflow.md): issue, OpenSpec change,
   design system for views, implementation, checks, draft PR, code review at
   `high` or above, archive.
2. The OpenSpec change is the source of truth for requirements, design and tasks.
   The document in `docs/features/` is a short record that links to it.
3. CI enforces what a script can check: OpenSpec validation, imports between
   layers, branch and PR names, and the PR description.
4. Documentation, docstrings and comments are in English. The interface stays in
   Spanish because its users read Spanish. The text that already existed in
   Spanish was translated right after this decision; its file names were kept.

## Alternatives considered

| alternative | for | against |
|---|---|---|
| Written rules only | nothing to maintain | easy to skip without noticing |
| Automatic code review in GitHub Actions | does not depend on the author | needs an API key stored as a secret and has a cost per PR |
| Review run from Claude Code and recorded in the PR (chosen) | no secret in the repository | CI trusts what the PR says |

## Consequences

- **Positive:** a PR that skips a step fails with a message that says what is
  missing.
- **Costs:** more work per PR; small changes must state why they have no spec.
- **Limit:** a failing check only blocks the merge if `main` is protected with
  required checks in the GitHub settings.
- **Updated:** `CLAUDE.md`, `docs/README.md`, `docs/architecture.md`,
  `docs/features/_TEMPLATE.md`, `openspec/`, `.github/`. New: `CONTRIBUTING.md` and
  `CHANGELOG.md`.
