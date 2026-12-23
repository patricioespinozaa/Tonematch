# openspec/

Los cambios con comportamiento nuevo se diseñan con
[OpenSpec](https://github.com/Fission-AI/OpenSpec) (esquema `spec-driven`).

| carpeta | qué contiene |
|---|---|
| `config.yaml` | esquema, contexto y reglas para escribir los artefactos |
| `changes/<nombre>/` | cambio en curso: `proposal.md`, `specs/`, `design.md`, `tasks.md` |
| `changes/archive/` | cambios terminados |
| `specs/` | comportamiento vigente; se actualiza al archivar un cambio |

## Flujo

Los pasos, de la propuesta al archivo del cambio, están en
[`docs/workflow.md`](../docs/workflow.md). Los cambios nuevos se escriben en
inglés.

La herramienta no es una dependencia del proyecto: se ejecuta con
`npx @fission-ai/openspec@2.4.2 <comando>` (Node 22.20 o superior).

## Cambios en curso

| cambio | feature |
|---|---|
| [`add-song-sheets`](changes/add-song-sheets/proposal.md) | [F0011](../docs/features/F0011-fichas-de-cancion.md) |
| [`add-tab-practice`](changes/add-tab-practice/proposal.md) | [F0012](../docs/features/F0012-practicador-de-tablaturas.md) |
