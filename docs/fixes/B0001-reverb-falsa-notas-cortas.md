# B0001 — Reverb falsa en tomas secas con notas cortas

| campo | valor |
|---|---|
| **Estado** | `corregido` |
| **Severidad** | alta: sugerencias equivocadas |
| **Autor** | p.bastian.2021@gmail.com |
| **Detectado** | 2026-12-23, al ensayar con audio sintético la prueba con grabaciones reales (F0010) |
| **Corregido** | 2026-12-23 |
| **Módulo** | análisis |
| **Feature afectada** | F0009 |
| **Issue / PR** | — |

## 1. Síntoma

Dos tomas secas del mismo patch, con notas cortas y separadas, reciben una
sugerencia de reverb. Por ejemplo: `bajar reverb (decay ≈ 0,0 s)`.

## 2. Cómo reproducirlo

`tonematch evaluate`, con el caso `same_tone_staccato` agregado en este fix y
sin la corrección.

- **Esperado:** ninguna sugerencia.
- **Obtenido:** `bajar reverb (decay ≈ 0,0 s)`.
- **Entorno:** Linux, señal sintética de 30 s.

## 3. Causa raíz

`Dynamics.reverb_s` daba prioridad a la cola medida: bastaban 3 notas con cola
para calcular un RT60, aunque la misma toma tuviera 30 silencios secos. Esas
pocas colas aparecen por azar, y cuanto más larga es la toma, más fácil es
juntar 3. La evaluación no lo veía porque no tenía un caso de notas cortas sin
cambios.

## 4. Solución

La toma se considera seca si tiene al menos 3 silencios secos y al menos tantos
silencios como colas. La regla se apoya en 8 tomas sintéticas nuevas por
condición, de 12 y 30 s:

| condición | colas | silencios secos |
|---|---|---|
| seca (gain bajo y medio) | 0–5 | 9–42 |
| seca, muy saturada | 1–5 | 3–21 |
| seca, con compresor | 0 | 20–50 |
| delay de 375 ms | 1–14 | 1 |
| reverb de 0,4 a 3 s | 12–43 | 0 |

**Descartado:** subir el mínimo de 3 colas. El número de colas por azar crece
con la duración, así que un mínimo fijo solo mueve el problema.

**Resultado:** pares del mismo patch con notas cortas que reciben alguna
sugerencia, 8 por celda:

| | 12 s | 20 s | 30 s |
|---|---|---|---|
| antes | 4/8 | 6/8 | 7/8 |
| después | 3/8 | 1/8 | 1/8 |

Ninguna de las que quedan es de reverb: a 12 s son dos de delay y una de Bass;
a 20 y 30 s, una de Bass. No se tratan aquí.

`tonematch evaluate`: 18/18, 0 falsos positivos y 3,3 puntos de error medio en
EQ. Antes: 17/17, 0 y 3,3.

## 5. Test de regresión

| test | archivo | falla antes del fix | pasa después |
|---|---|---|---|
| caso `same_tone_staccato` (`test_all_cases_pass`) | `src/tonematch/evaluation/cases.py` | sí | sí |
| `test_reverb_needs_more_tails_than_dry_gaps` | `tests/analysis/test_dynamics.py` | sí | sí |

## 6. Impacto

- Conviene repetir las comparaciones de tomas con notas cortas que hayan
  sugerido cambiar la reverb.
- El formato del informe no cambia.
- F0009 §11 y `README.md` tienen el resultado nuevo de la evaluación.

## 7. Historial

| fecha | autor | cambio |
|---|---|---|
| 2026-12-23 | p.bastian.2021@gmail.com | creado y corregido |
