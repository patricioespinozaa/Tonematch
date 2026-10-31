# Plantilla de ADR — tonematch

Un ADR (Architecture Decision Record) registra una decisión que afecta a todo
el proyecto o cambia una regla de `CLAUDE.md`. Las decisiones locales de una
feature van en la sección 10 de su documento.

**Cómo usarla:** copiar a `docs/adr/ADR-NNNN-titulo-corto.md` y agregar la
fila al índice en `docs/README.md`. Un ADR aceptado no se reescribe: si la
decisión cambia, se crea uno nuevo y el anterior pasa a "reemplazado por".

---

# ADR-NNNN — Título de la decisión

| campo | valor |
|---|---|
| **Estado** | `propuesto` · `aceptado` · `rechazado` · `reemplazado por ADR-NNNN` |
| **Fecha** | AAAA-MM-DD |
| **Autor** | nombre (email) |
| **Origen** | FNNNN, BNNNN, ANNNN o conversación |

## Contexto

Qué situación obliga a decidir, con los datos relevantes.

## Decisión

Lo que se decide, en forma afirmativa ("Usamos…", "No hacemos…").

## Alternativas consideradas

| alternativa | a favor | en contra |
|---|---|---|

## Consecuencias

- **Positivas:** …
- **Negativas / costos:** …
- **Qué hay que actualizar:** `CLAUDE.md`, `docs/architecture.md`, features
  afectadas.
