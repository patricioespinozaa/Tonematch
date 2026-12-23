# openspec/

Changes with new behavior are designed with
[OpenSpec](https://github.com/Fission-AI/OpenSpec) (`spec-driven` schema).

| folder | contents |
|---|---|
| `config.yaml` | schema, context and rules for writing the artifacts |
| `changes/<name>/` | change in progress: `proposal.md`, `specs/`, `design.md`, `tasks.md` |
| `changes/archive/` | finished changes |
| `specs/` | current behavior; updated when a change is archived |

## Workflow

The steps, from the proposal to archiving the change, are in
[`docs/workflow.md`](../docs/workflow.md).

The tool is not a project dependency: run it with
`npx @fission-ai/openspec@2.4.2 <command>` (Node 22.20 or later).

## Changes in progress

| change | feature |
|---|---|
| [`add-llm-advice`](changes/add-llm-advice/proposal.md) | [F0004](../docs/features/F0004-recomendaciones-con-llm.md) |
| [`add-song-sheets`](changes/add-song-sheets/proposal.md) | [F0011](../docs/features/F0011-fichas-de-cancion.md) |
| [`add-tab-practice`](changes/add-tab-practice/proposal.md) | [F0012](../docs/features/F0012-practicador-de-tablaturas.md) |
