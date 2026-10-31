# Plantilla de investigación — tonematch

Una investigación responde una pregunta antes de comprometerse a construir algo
(¿se puede escribir un patch al G1X Four por SysEx? ¿qué separador aísla mejor
la guitarra?). Su resultado es una recomendación, no código de producción. Los
prototipos van en `research/` en la raíz o en una rama, nunca en `src/`.

**Cómo usarla:** copiar a `docs/research/RNNNN-tema.md` y agregar la fila al
índice en `docs/README.md`.

---

# RNNNN — Pregunta de investigación

| campo | valor |
|---|---|
| **Estado** | `en curso` · `concluida` · `abandonada` |
| **Autor** | nombre (email) |
| **Fecha** | AAAA-MM-DD |
| **Tiempo asignado** | p. ej. 2 días (al vencer, se concluye con lo que haya) |
| **Alimenta a** | FNNNN |

## 1. Pregunta

Una frase. Qué decisión depende de la respuesta.

## 2. Qué ya se sabe

Fuentes (repositorios, documentación, foros) con enlace y licencia si se piensa
reutilizar código.

## 3. Experimentos

| # | qué se probó | cómo | resultado |
|---|---|---|---|

## 4. Conclusión y recomendación

Respuesta a la pregunta, nivel de confianza y siguiente paso (crear FNNNN,
descartar, investigar más).

## 5. Riesgos detectados

…
