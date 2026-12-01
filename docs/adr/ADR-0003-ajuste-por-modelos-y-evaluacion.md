# ADR-0003 — Ajuste por modelos con incertidumbre, validado por una evaluación con respuesta conocida

| campo | valor |
|---|---|
| **Estado** | `aceptado` (precisa ADR-0002: sigue sin LLM, pero las reglas fijas se reemplazan) |
| **Fecha** | 2026-10-31 |
| **Autor** | p.bastian.2021@gmail.com |
| **Origen** | F0009 |

## Contexto

Las reglas fijas de v0.2 (un control por banda, umbral de 2 dB) sugerían
cambios equivocados con frecuencia, y no había forma de medirlo.

## Decisión

1. Toda decisión del algoritmo se valida con `tonematch evaluate` (casos
   sintéticos con respuesta conocida). Un cambio que baje el número de casos
   correctos o agregue falsos positivos no se acepta sin un ADR.
2. Las sugerencias de EQ salen de un ajuste por mínimos cuadrados con modelos
   de cada perilla, ponderado por la incertidumbre medida, robusto y con
   selección hacia adelante. Los umbrales se expresan en errores típicos o en
   percentiles de la distribución nula, no en dB fijos.
3. Los casos que no se pueden resolver sin generar falsos positivos se
   registran como **limitaciones conocidas** en la evaluación, en lugar de
   forzar umbrales.

## Alternativas consideradas

| alternativa | a favor | en contra |
|---|---|---|
| Ajustar reglas fijas con audio real | rápido | no hay verdad conocida; no medible |
| Modelo entrenado | podría aprender interacciones | no hay datos; opaco |
| Ajuste por modelos + evaluación (elegida) | medible, explicable, umbrales con base estadística | depende de que la evaluación sintética represente bien el audio real |

## Consecuencias

- **Positivas:** 17/17 casos y 0 falsos positivos frente a 3/17 y 14; cualquier
  cambio futuro tiene una vara objetiva.
- **Negativas:** la evaluación tarda ~40 s; falta validar con audio real.
- **Qué actualizar:** `CLAUDE.md` (regla de evaluación), `docs/architecture.md`.
