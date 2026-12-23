# F0012 — Practicador de tablaturas: ver la tab, contar el ritmo y repetir partes con metrónomo

| campo | valor |
|---|---|
| **Estado** | `borrador` |
| **Tipo** | feature |
| **Autor** | p.bastian.2021@gmail.com |
| **Revisor** | auto-revisión |
| **Creado** | 2026-12-23 |
| **Última actualización** | 2026-12-23 |
| **Versión del documento** | 0.2 |
| **Módulo** | web · CLI · transversal (nuevo `tabs/`) |
| **Cambio OpenSpec** | [`openspec/changes/add-tab-practice/`](../../openspec/changes/add-tab-practice/proposal.md) |
| **Issue** | [#16](https://github.com/patricioespinozaa/Tonematch/issues/16) |
| **Rama / PR** | [PR 2](https://github.com/patricioespinozaa/Tonematch/pull/2) |
| **Relacionado** | R0002 §4.4 (origen), F0011 (la ficha puede enlazar su tab), F0007 (interfaz web local), `docs/architecture.md` |

> Los requisitos, el diseño y las tareas viven en el cambio de OpenSpec mientras está
> en curso. Aquí queda el registro de la feature.

## 0. Resumen

Una vista **Practicar** en `tonematch serve` dibuja la tablatura de una
canción, mueve un cursor al ritmo de un metrónomo, muestra qué contar en cada
nota ("1 e y a") y permite repetir un compás o una sección, ir nota a nota y
bajar el tempo. La tab la carga el músico desde su PC: nunca entra al
repositorio ni sale de su computadora.

## 1. Contexto y problema

- **Problema:** con el tono ya armado, lo difícil es tocar la parte: leer las
  barras de corcheas y semicorcheas, saber qué notas van con palm mute, contar
  el galope y no perderse en los compases de silencio. Los sitios de tabs
  limitan la velocidad lenta y el loop a planes de pago.
- **Estado actual:** tonematch no tiene nada para practicar. La interfaz web
  (F0007) solo compara tomas.
- **Evidencia:** R0002 §4.4. Un prototipo hecho a mano para *Delusions of
  Saviour* (39 compases, dos guitarras en la intro, cambios de tempo y de
  compás) resolvió las dudas de ritmo que las explicaciones en texto no
  resolvían.

## 2. Objetivo y métricas de éxito

Al terminar, el músico puede cargar una tab en el formato de `design.md` y
practicarla en el navegador, con tempo regulable, repetición y navegación,
sin conexión a internet y sin que la tab salga de su PC.

| métrica | valor actual | objetivo | cómo se mide |
|---|---|---|---|
| Tiempo de carga de una tab de 40 compases | — | < 1 s | prueba manual |
| Desfase entre el click y el cursor | — | imperceptible (< 30 ms) | prueba manual con audífonos |
| Dependencias nuevas | — | 0 | `pyproject.toml`, sin build |
| Funciona a 390 px de ancho sin scroll horizontal | — | sí | prueba en navegador |
| Tabs de ejemplo válidas | 0 | 2 (sintéticas) | `tonematch tab validate` |

## 3. Usuarios

| usuario | qué necesita | qué cambia para él |
|---|---|---|
| Músico | aprender una parte compás por compás, al tempo que pueda | carga su tab y practica con loop, cursor y conteo |
| Contribuidor | un formato de tab estable y validable | esquema versionado con validador en Python y tests |

Depende del equipo: nada del pedal. Solo un navegador con Web Audio.

## 4. Alcance

Ver [`proposal.md`](../../openspec/changes/add-tab-practice/proposal.md#what-changes).

## 5. Requisitos

Ver [`tab-format`](../../openspec/changes/add-tab-practice/specs/tab-format/spec.md) y [`tab-practice`](../../openspec/changes/add-tab-practice/specs/tab-practice/spec.md). Cada requisito conserva su identificador R-NN.

## 6. Escenarios y criterios de aceptación

Ver los escenarios de cada requisito en los mismos archivos de la sección 5.

## 7. Diseño de la solución

Ver [Architecture](../../openspec/changes/add-tab-practice/design.md#architecture) en `design.md`.

## 8. Contratos y datos

Ver [Contracts and Data](../../openspec/changes/add-tab-practice/design.md#contracts-and-data) en `design.md`.

## 9. Interfaz y experiencia de uso

Ver [User Experience](../../openspec/changes/add-tab-practice/design.md#user-experience) en `design.md`.

## 10. Decisiones

Ver [Decisions](../../openspec/changes/add-tab-practice/design.md#decisions) en `design.md`.

## 11. IA / ML y heurísticas de audio

Ver [Audio and Heuristics](../../openspec/changes/add-tab-practice/design.md#audio-and-heuristics) en `design.md`.

## 12. Seguridad, derechos y equipo

Ver [Security, Rights and Gear](../../openspec/changes/add-tab-practice/design.md#security-rights-and-gear) en `design.md`.

## 13. Riesgos, dependencias y preguntas abiertas

Ver [Risks / Trade-offs](../../openspec/changes/add-tab-practice/design.md#risks--trade-offs) en `design.md`.

## 14. Plan de implementación

Ver [`tasks.md`](../../openspec/changes/add-tab-practice/tasks.md). El avance se marca ahí.

## 15. Tests

Cada tarea de [`tasks.md`](../../openspec/changes/add-tab-practice/tasks.md) indica el test o la prueba manual que la verifica.

## 16. Resultado

Pendiente.

## 17. Historial

| fecha | versión | autor | cambio |
|---|---|---|---|
| 2026-12-23 | 0.1 | p.bastian.2021@gmail.com | creado a partir de R0002 y del prototipo de práctica |
| 2026-12-23 | 0.2 | p.bastian.2021@gmail.com | requisitos, diseño y tareas pasan al cambio de OpenSpec; este documento queda como ficha y registro |
