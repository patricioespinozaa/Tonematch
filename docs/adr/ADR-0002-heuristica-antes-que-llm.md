# ADR-0002 — Medir con DSP y decidir con reglas; el LLM llega después

| campo | valor |
|---|---|
| **Estado** | `aceptado` |
| **Fecha** | 2026-10-30 |
| **Autor** | p.bastian.2021@gmail.com |
| **Origen** | F0001 |

## Contexto

Las sugerencias se podrían generar con reglas fijas, con un modelo entrenado o
pidiéndoselas a un LLM (Claude) a partir del audio o de sus medidas.

## Decisión

1. Las **medidas** (bandas, brillo, saturación, dinámica) siempre se calculan
   con DSP determinista en `analysis/`. Nunca se pide a un LLM que "escuche".
2. Las **sugerencias** de la v0.1 salen de reglas explicables en
   `recommend/rules.py`.
3. Un LLM podrá usarse más adelante (F0004) para traducir el informe JSON a
   parámetros concretos del catálogo y explicarlos, recibiendo solo números,
   nunca el audio.

## Alternativas consideradas

| alternativa | a favor | en contra |
|---|---|---|
| Reglas (elegida) | testeables, sin costo, sin red, explicables | rígidas; hay que calibrarlas |
| Modelo entrenado | podría captar relaciones complejas | no hay datos de entrenamiento |
| LLM directo | flexible, conoce los equipos | no medible, puede inventar, costo por llamada |

## Consecuencias

- **Positivas:** resultados reproducibles; el informe JSON es la interfaz
  estable hacia un futuro LLM.
- **Negativas:** la calidad depende de calibrar umbrales con audio real.
- **Qué actualizar:** `CLAUDE.md` (regla: no meter lógica de LLM en
  `analysis/`).
