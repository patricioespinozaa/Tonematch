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

1. **Proponer.** `openspec new change <nombre>` y completar los cuatro
   artefactos. Crear también `docs/features/FNNNN-*.md` como ficha corta que
   enlaza el cambio (regla 1 de `CLAUDE.md`).
2. **Validar.** `openspec validate --all --strict`.
3. **Implementar.** Seguir `tasks.md` y marcar cada casilla al terminarla.
4. **Archivar.** `openspec archive <nombre>` pasa los requisitos a `specs/`.
   Completar las secciones 16 y 17 del documento de la feature.

La herramienta no es una dependencia del proyecto: se ejecuta con
`npx @fission-ai/openspec@2.4.2 <comando>` (Node 22.20 o superior).

## Cambios en curso

| cambio | feature |
|---|---|
| [`add-song-sheets`](changes/add-song-sheets/proposal.md) | [F0011](../docs/features/F0011-fichas-de-cancion.md) |
| [`add-tab-practice`](changes/add-tab-practice/proposal.md) | [F0012](../docs/features/F0012-practicador-de-tablaturas.md) |
