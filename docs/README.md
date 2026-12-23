# Documentación de tonematch

**¿Vas a hacer una feature?** Empieza por [`workflow.md`](workflow.md) (en inglés).

Índice único de documentos. Cada PR que crea un documento agrega su fila aquí.

## Estructura

| carpeta | qué contiene | prefijo | plantilla |
|---|---|---|---|
| `features/` | ficha y registro de cada funcionalidad; el diseño va en OpenSpec | `F0001` | [`features/_TEMPLATE.md`](features/_TEMPLATE.md) |
| `fixes/` | corrección de comportamientos incorrectos ya en `main` | `B0001` | [`fixes/_TEMPLATE.md`](fixes/_TEMPLATE.md) |
| `audits/` | revisiones con alcance definido y sus hallazgos | `A0001` | [`audits/_TEMPLATE.md`](audits/_TEMPLATE.md) |
| `adr/` | decisiones que afectan a todo el proyecto | `ADR-0001` | [`adr/_TEMPLATE.md`](adr/_TEMPLATE.md) |
| `research/` | investigaciones previas a construir algo | `R0001` | [`research/_TEMPLATE.md`](research/_TEMPLATE.md) |
| [`../openspec/`](../openspec/README.md) | requisitos, diseño y tareas de los cambios en curso | — | la genera OpenSpec |
| [`workflow.md`](workflow.md) | pasos de cada feature, de la propuesta a la fusión | — | — |
| `architecture.md` | cómo está organizado el código y por qué | — | — |

**Numeración:** cada prefijo tiene su propia secuencia; el siguiente número es
el más alto de su tabla más uno. Los números no se reutilizan, ni siquiera si
un documento se descarta.

**Cuándo crear qué** (todo empieza con un issue):

- ¿Algo nuevo que hará el programa? → cambio de OpenSpec y su ficha en `features/`.
- ¿Algo que ya hace, pero mal? → fix (si es trivial, basta el commit).
- ¿No sé si se puede o cómo? → investigación, luego feature.
- ¿Una regla que afecta a todo el código? → ADR.
- ¿Revisar el estado de algo existente? → auditoría.

## Features

| ID | título | estado | módulo |
|---|---|---|---|
| [F0001](features/F0001-comparacion-offline.md) | Comparación offline de tono con sugerencias | implementada (heurística reemplazada por F0009) | análisis · recomendaciones · CLI |
| [F0002](features/F0002-catalogo-g1x-four.md) | Catálogo del Zoom G1X Four y sugerencias con parámetros reales | implementada | catálogo · recomendaciones · CLI · web |
| [F0007](features/F0007-interfaz-web-local.md) | Interfaz web local: subir archivos, informe e iteraciones | implementada | web · CLI |
| [F0009](features/F0009-analisis-v2.md) | Análisis v2: medidas robustas, ajuste por modelos, calibración y efectos | implementada | análisis · recomendaciones · evaluación |
| [F0010](features/F0010-grabaciones-reales.md) | Evaluación con grabaciones reales ([guía de grabación](features/F0010-guia-de-grabacion.md)) | en curso: faltan las grabaciones | evaluación |
| [F0011](features/F0011-fichas-de-cancion.md) | Fichas de canción: guardar, validar y repetir la configuración de una canción | borrador | catálogo · CLI · songs |
| [F0012](features/F0012-practicador-de-tablaturas.md) | Practicador de tablaturas: ver la tab, contar el ritmo y repetir partes con metrónomo | borrador | web · CLI · tabs |

El issue de cada feature abierta está enlazado en su ficha.

### Hoja de ruta (aún sin documento)

| ID reservado | idea | depende de | issue |
|---|---|---|---|
| F0003 | Separar la guitarra de una mezcla con Demucs, con caché | F0001 | [#9](https://github.com/patricioespinozaa/Tonematch/issues/9) |
| F0004 | Recomendaciones con LLM a partir del informe JSON y el catálogo | F0001, F0002 | [#10](https://github.com/patricioespinozaa/Tonematch/issues/10) |
| F0005 | Leer y escribir patches del pedal por USB MIDI (experimental) | R0001, F0002 | [#11](https://github.com/patricioespinozaa/Tonematch/issues/11) |
| F0006 | Modo en vivo (comparación mientras se toca) | F0001 | [#12](https://github.com/patricioespinozaa/Tonematch/issues/12) |
| F0008 | Reproducción A/B y selección del fragmento sobre la forma de onda | F0007 | [#13](https://github.com/patricioespinozaa/Tonematch/issues/13) |
| F0013 | Usar la ficha de canción como punto de partida de `compare` y guardar en ella lo marcado como "Aplicado" | F0011, F0002 | [#17](https://github.com/patricioespinozaa/Tonematch/issues/17) |

## Fixes

| ID | título | severidad | estado |
|---|---|---|---|
| [B0001](fixes/B0001-reverb-falsa-notas-cortas.md) | Reverb falsa en tomas secas con notas cortas | alta | corregido |

## Auditorías

| ID | título | fecha | estado |
|---|---|---|---|
| — | — | — | — |

## ADRs

| ID | decisión | estado |
|---|---|---|
| [ADR-0001](adr/ADR-0001-comparacion-offline-primero.md) | Comparar archivos antes que audio en vivo | aceptado |
| [ADR-0002](adr/ADR-0002-heuristica-antes-que-llm.md) | Medir con DSP y decidir con reglas; el LLM después | aceptado (precisado por ADR-0003) |
| [ADR-0003](adr/ADR-0003-ajuste-por-modelos-y-evaluacion.md) | Ajuste por modelos con incertidumbre, validado con evaluación de respuesta conocida | aceptado |
| [ADR-0004](adr/ADR-0004-feature-workflow.md) | One workflow for every feature, checked in CI | aceptado |

## Investigaciones

| ID | pregunta | estado |
|---|---|---|
| R0001 (reservado, [#8](https://github.com/patricioespinozaa/Tonematch/issues/8)) | ¿Se puede leer/escribir un patch del G1X Four por SysEx de forma segura? | pendiente |
| [R0002](research/R0002-traducir-tono-de-una-cancion.md) | ¿Cómo se traduce el tono de una canción a una configuración repetible para mi equipo? | concluida |
