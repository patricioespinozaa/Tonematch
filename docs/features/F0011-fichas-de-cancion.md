# F0011 — Fichas de canción: guardar, validar y repetir la configuración de una canción

| campo | valor |
|---|---|
| **Estado** | `borrador` |
| **Tipo** | feature |
| **Autor** | p.bastian.2021@gmail.com |
| **Revisor** | auto-revisión |
| **Creado** | 2026-12-23 |
| **Última actualización** | 2026-12-23 |
| **Versión del documento** | 0.2 |
| **Módulo** | catálogo · CLI · transversal (nuevo `songs/`) |
| **Cambio OpenSpec** | [`openspec/changes/add-song-sheets/`](../../openspec/changes/add-song-sheets/proposal.md) |
| **Issue** | [#15](https://github.com/patricioespinozaa/Tonematch/issues/15) |
| **Rama / PR** | [PR 2](https://github.com/patricioespinozaa/Tonematch/pull/2) |
| **Relacionado** | R0002 (origen), F0002 (catálogo), F0012 (practicador), F0013 (reservado: la ficha como punto de partida de la comparación), `docs/architecture.md` |

> Los requisitos, el diseño y las tareas viven en el cambio de OpenSpec mientras está
> en curso. Aquí queda el registro de la feature.

## 0. Resumen

Una **ficha de canción** guarda en un archivo cómo sonar como una canción con
tu equipo: afinación, tempo, perillas del amplificador, la cadena del patch
con cada parámetro, ajustes finos y fuentes. tonematch crea la ficha desde una
plantilla, la valida y avisa de errores de armado conocidos (dos etapas de
ampli, gate mal ubicado, dos modulaciones). Así, sumar una canción nueva es
completar una ficha, no empezar de cero.

## 1. Contexto y problema

- **Problema:** las configuraciones de canción viven en capturas, notas y
  conversaciones. El ampli no guarda presets, y el patch del pedal no dice de
  dónde salió cada valor ni qué tocar si suena mal. Al pasar a otra canción
  se repiten los mismos errores.
- **Estado actual:** tonematch compara tomas (F0009) y sugiere perillas, pero
  no tiene dónde guardar la configuración de una canción ni un punto de
  partida para la comparación.
- **Evidencia:** R0002. Seis canciones armadas a mano, con dos sugerencias de
  parámetros al revés (Attack del Comp, MdCut) y tres problemas recurrentes
  (ruido por apilar ganancia, gate mal ubicado, efecto sin memoria).

## 2. Objetivo y métricas de éxito

Al terminar, el músico puede crear, validar y consultar desde la CLI una
ficha por canción, y las seis canciones de R0002 existen como fichas de
ejemplo que pasan la validación.

| métrica | valor actual | objetivo | cómo se mide |
|---|---|---|---|
| Fichas de ejemplo válidas | 0 | 6/6 | `tonematch song validate examples/songs/*.json` |
| Reglas de armado con test positivo y negativo | 0 | 5/5 (L-01 a L-05) | `pytest tests/songs/test_lint.py` |
| Tiempo para crear una ficha nueva con la plantilla | — | ≤ 15 min | prueba manual con una canción nueva |
| Dependencias nuevas | — | 0 | `pyproject.toml` |

## 3. Usuarios

| usuario | qué necesita | qué cambia para él |
|---|---|---|
| Músico | guardar y repetir la configuración de cada canción | una ficha por canción, con avisos cuando arma algo que suele sonar mal |
| Contribuidor | un formato estable para agregar canciones o reglas | esquema versionado, reglas como funciones puras con su test |
| Sistema / LLM (F0004) | contexto de la configuración actual | puede recibir la ficha (JSON) junto al informe, sin audio |

Depende del equipo: los nombres de bloques son los del G1X Four; el ampli
real es libre (sus controles se guardan como pares nombre-valor).

## 4. Alcance

Ver [`proposal.md`](../../openspec/changes/add-song-sheets/proposal.md#what-changes).

## 5. Requisitos

Ver [`song-sheets`](../../openspec/changes/add-song-sheets/specs/song-sheets/spec.md) y [`song-sheet-checks`](../../openspec/changes/add-song-sheets/specs/song-sheet-checks/spec.md). Cada requisito conserva su identificador R-NN.

## 6. Escenarios y criterios de aceptación

Ver los escenarios de cada requisito en los mismos archivos de la sección 5.

## 7. Diseño de la solución

Ver [Architecture](../../openspec/changes/add-song-sheets/design.md#architecture) en `design.md`.

## 8. Contratos y datos

Ver [Contracts and Data](../../openspec/changes/add-song-sheets/design.md#contracts-and-data) en `design.md`.

## 9. Interfaz y experiencia de uso

Ver [User Experience](../../openspec/changes/add-song-sheets/design.md#user-experience) en `design.md`.

## 10. Decisiones

Ver [Decisions](../../openspec/changes/add-song-sheets/design.md#decisions) en `design.md`.

## 11. IA / ML y heurísticas de audio

Ver [Audio and Heuristics](../../openspec/changes/add-song-sheets/design.md#audio-and-heuristics) en `design.md`.

## 12. Seguridad, derechos y equipo

Ver [Security, Rights and Gear](../../openspec/changes/add-song-sheets/design.md#security-rights-and-gear) en `design.md`.

## 13. Riesgos, dependencias y preguntas abiertas

Ver [Risks / Trade-offs](../../openspec/changes/add-song-sheets/design.md#risks--trade-offs) en `design.md`.

## 14. Plan de implementación

Ver [`tasks.md`](../../openspec/changes/add-song-sheets/tasks.md). El avance se marca ahí.

## 15. Tests

Cada tarea de [`tasks.md`](../../openspec/changes/add-song-sheets/tasks.md) indica el test o la prueba manual que la verifica.

## 16. Resultado

Pendiente.

## 17. Historial

| fecha | versión | autor | cambio |
|---|---|---|---|
| 2026-12-23 | 0.1 | p.bastian.2021@gmail.com | creado a partir de R0002 |
| 2026-12-23 | 0.2 | p.bastian.2021@gmail.com | requisitos, diseño y tareas pasan al cambio de OpenSpec; este documento queda como ficha y registro |
