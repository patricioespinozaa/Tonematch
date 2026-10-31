# Plantilla de feature — tonematch

Una feature se documenta **antes** de implementarse y se actualiza cada vez que
cambia su alcance. Este documento es a la vez el diseño de trabajo y el registro
(changelog) que se enlaza desde el issue.

**Cómo usarla**

- Copiar a `docs/features/FNNNN-nombre-corto.md` (`F` + cuatro dígitos
  correlativos, nombre en minúsculas con guiones, p. ej.
  `F0004-recomendaciones-llm.md`). El siguiente número es el `F` más alto del
  índice en `docs/README.md` más uno. Agregar la fila al índice en el mismo PR.
- Una sección que no aplica dice "N/A" más una línea explicando por qué. No se
  borra: así queda claro que se consideró.
- El PR que implementa la feature enlaza este documento y la evidencia de que
  funciona (salida de tests, informe de comparación, métricas de evaluación).
- `CLAUDE.md` y el resto de `docs/` tienen prioridad sobre este documento. Si la
  feature los contradice, decirlo en la sección 10 y proponer el ADR
  correspondiente.

**Relación con OpenSpec (opcional).** Si se usa OpenSpec, cada sección indica
el artefacto que la alimenta en `openspec/changes/<nombre>/`. Al archivar el
cambio, este documento se genera o actualiza a partir de esos artefactos. Sin
OpenSpec, las etiquetas solo indican en qué momento se completa cada sección.

| etiqueta | artefacto OpenSpec | secciones |
|---|---|---|
| `[proposal]` | `proposal.md` | 0, 1, 2, 3, 4 |
| `[specs]` | `specs/**/spec.md` | 5, 6 |
| `[design]` | `design.md` | 7, 8, 9, 10, 11, 12, 13 |
| `[tasks]` | `tasks.md` | 14, 15 |
| `[archive]` | al cerrar el cambio | 16, 17 |

---

# FNNNN — Título de la feature

| campo | valor |
|---|---|
| **Estado** | `borrador` · `en revisión` · `aprobada` · `en curso` · `implementada` · `descartada` · `reemplazada por FNNNN` |
| **Tipo** | feature · refactor · deuda técnica · investigación |
| **Autor** | nombre (email) |
| **Revisor** | nombre, o "auto-revisión" mientras el proyecto sea de una persona |
| **Creado** | AAAA-MM-DD |
| **Última actualización** | AAAA-MM-DD |
| **Versión del documento** | 0.1 |
| **Módulo** | audio · análisis · recomendaciones · catálogo · separación · LLM · pedal (MIDI) · CLI · transversal |
| **Cambio OpenSpec** | `openspec/changes/<nombre>/` (si aplica) |
| **Issue** | enlace |
| **Rama / PR** | `rama`, enlaces cuando existan |
| **Relacionado** | otras features, ADRs, fixes, auditorías, `docs/architecture.md` |

## 0. Resumen `[proposal]`

Dos a cuatro líneas sin tecnicismos: qué cambia para quien toca la guitarra y por
qué. Debe entenderse sin leer el resto; es el texto que va al issue y al
changelog.

## 1. Contexto y problema `[proposal]`

- **Problema u oportunidad:** qué pasa hoy, a quién, y qué pasa si no se hace.
- **Estado actual:** cómo funciona hoy (enlazar a `docs/features/` si ya hay
  algo relacionado).
- **Evidencia:** prueba con audio real, issue, auditoría, métrica o comentario
  de usuario de donde sale.

## 2. Objetivo y métricas de éxito `[proposal]`

Objetivo en una o dos frases verificables: "Al terminar, [usuario] puede
[acción], con [garantía]."

| métrica | valor actual | objetivo | cómo se mide |
|---|---|---|---|

Métricas habituales en este proyecto: distancia espectral entre mi grabación y
la referencia antes y después de aplicar las sugerencias, número de
iteraciones hasta "suena parecido", tiempo de análisis por canción.

## 3. Usuarios `[proposal]`

| usuario (músico · contribuidor · sistema/LLM) | qué necesita | qué cambia para él |
|---|---|---|

Indicar si depende del equipo del usuario (modelo de pedalera, firmware,
guitarra, interfaz de audio o grabación con celular).

## 4. Alcance `[proposal]`

### 4.1 Incluido

- …

### 4.2 Fuera de alcance

Lo que alguien podría suponer que está incluido pero no lo está. Es la sección
que más malentendidos evita.

- …

### 4.3 Después (backlog)

Lo que se consideró y se deja para otra iteración, con el motivo.

- …

## 5. Requisitos `[specs]`

Numerados para que tareas, tests y PRs puedan referenciarlos. Cada requisito
funcional tiene al menos un escenario en la sección 6.

| ID | requisito | tipo (funcional · no funcional) | prioridad (Must · Should · Could) |
|---|---|---|---|
| R-01 | El sistema DEBE … | funcional | Must |

No funcionales a revisar siempre: tiempo de análisis con canciones completas
(3–6 min), formatos de audio admitidos, funcionamiento sin conexión, costo de
llamadas a un LLM, compatibilidad Windows/macOS/Linux, riesgo para el pedal.

## 6. Escenarios y criterios de aceptación `[specs]`

Un escenario por comportamiento verificable, incluidos los casos borde
(silencio, audio muy corto, formato no admitido, estéreo, frecuencias de
muestreo distintas, pedal desconectado, fragmentos que no coinciden).

```
R-01 · Escenario: nombre corto
  DADO  [estado inicial]
  CUANDO [acción]
  ENTONCES [resultado observable]
```

## 7. Diseño de la solución `[design]`

- **Flujo principal:** paso a paso o diagrama, de punta a punta (CLI → carga de
  audio → análisis → comparación → recomendaciones → informe / pedal).
- **Dónde vive cada responsabilidad:** módulo y función dentro de
  `src/tonematch/` (ver `docs/architecture.md`).
- **Trabajo pesado:** si algo tarda (separación con Demucs, llamadas a un LLM),
  indicar cómo se cachea y cómo se informa el progreso.

## 8. Contratos y datos `[design]`

### 8.1 Interfaz (CLI / API de Python)

| comando o función | entrada | salida | errores | consumidor |
|---|---|---|---|---|

Cambiar la forma del informe JSON o los argumentos de la CLI rompe a quien los
use: subir `REPORT_VERSION` y listar lo afectado.

### 8.2 Formatos de datos

| archivo o estructura | cambio | versión | compatibilidad con la anterior |
|---|---|---|---|

### 8.3 Entradas y salidas

| entrada o salida | ubicación (archivo local · `samples/` · caché) | formato | volumen esperado |
|---|---|---|---|

## 9. Interfaz y experiencia de uso `[design]`

Solo si hay cambios visibles (texto de la CLI, informe, futura UI).

- **Pantallas o comandos:** cuáles se crean o modifican; ejemplo de salida.
- **Estados:** sin datos · procesando · error · éxito · sin pedal conectado.
- **Mensajes:** qué ve el usuario ante cada error y qué puede hacer.
- **Coherencia:** mismo vocabulario que el resto (Gain, Bass, Middle, Treble,
  Presence) y mismo formato de informe.

## 10. Decisiones `[design]`

Una fila por decisión, con la alternativa descartada. Si cambia una regla del
proyecto, justificarlo aquí y proponer el ADR.

| # | decisión | alternativa descartada | por qué | quién / cuándo |
|---|---|---|---|---|

## 11. IA / ML y heurísticas de audio `[design]`

Si no hay modelos, prompts ni heurísticas nuevas, escribir "N/A".

- **Componente:** heurística de reglas, modelo de separación (Demucs), LLM
  (prompt), modelo propio.
- **Versión:** del modelo, del prompt o de los umbrales, y dónde queda
  registrada.
- **Evaluación:** conjunto de pares (mi grabación, referencia) usado, métrica,
  valor actual y objetivo.
- **Costo y límites:** tokens o llamadas por comparación, tiempo de CPU/GPU,
  tamaño de modelos descargados.
- **Reproducibilidad:** cómo repetir la evaluación (script, semilla, datos).

## 12. Seguridad, derechos y equipo `[design]`

- **Audio con derechos de autor:** nunca se sube al repositorio ni a fixtures;
  los tests usan señales sintéticas. Las pistas de referencia viven fuera de git.
- **Servicios externos:** qué se envía (audio, perfil numérico, patch) y a
  quién. Preferir enviar el perfil numérico, no el audio.
- **Secretos:** claves de API solo en variables de entorno, nunca en el repo.
- **Pedal:** si se escribe al dispositivo, exigir respaldo previo y modo de
  prueba (dry-run). Indicar qué pasa si el envío falla a la mitad.
- **Licencias:** código o datos de terceros reutilizados y su licencia.

## 13. Riesgos, dependencias y preguntas abiertas `[design]`

| riesgo | impacto (alto · medio · bajo) | mitigación |
|---|---|---|

**Dependencias:** qué tiene que existir antes (otra feature, catálogo, hardware
para probar) y quién lo resuelve.

**Preguntas abiertas:** numeradas, con responsable. Cuando se resuelven pasan a
la sección 10.

1. …

## 14. Plan de implementación `[tasks]`

Tareas de medio día o menos; cada una termina en un commit que deja algo
funcionando. El orden debe entregar algo usable pronto.

| # | tarea | requisito(s) | estimación | real |
|---|---|---|---|---|
| 1 | … | R-01 | 0,5 d | |

**Iteraciones** (si se entrega por partes):

| iteración | entrega | terminada cuando |
|---|---|---|

La columna "real" se completa al final, para mejorar las estimaciones.

## 15. Tests `[tasks]`

| escenario (sección 6) | test | tipo (unitario · integración · manual · evaluación) | archivo |
|---|---|---|---|

- pytest en la ruta espejo (`src/tonematch/x/y.py` → `tests/x/test_y.py`).
- Audio de prueba siempre sintético (`tests/conftest.py`).
- Pruebas con el pedal real: manuales, documentadas aquí con firmware y fecha.

## 16. Resultado `[archive]`

Se completa al cerrar.

- **Qué se entregó** (3 a 5 líneas, sin tecnicismos, para el changelog).
- **Diferencias con el plan** y por qué.
- **Deuda técnica pendiente** (con issue si aplica).
- **Docs actualizados:** `docs/…`, `CLAUDE.md`, nuevo ADR.

## 17. Historial

| fecha | versión | autor | cambio |
|---|---|---|---|
| AAAA-MM-DD | 0.1 | … | creado |
