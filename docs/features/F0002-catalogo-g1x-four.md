# F0002 — Catálogo del Zoom G1X Four y sugerencias con parámetros reales

| campo | valor |
|---|---|
| **Estado** | `implementada` |
| **Tipo** | feature |
| **Autor** | p.bastian.2021@gmail.com |
| **Revisor** | auto-revisión |
| **Creado** | 2026-12-23 |
| **Última actualización** | 2026-12-23 |
| **Versión del documento** | 1.0 |
| **Módulo** | catálogo · recomendaciones · CLI · web |
| **Cambio OpenSpec** | N/A |
| **Issue** | — |
| **Rama / PR** | `claude/project-thread-bmp3zb` |
| **Relacionado** | F0009 (motor), F0007 (web), F0011 y R0002 (PR 2: bloques relevados y fichas), F0004 y F0005 (usarán el catálogo) |

## 0. Resumen

Las sugerencias dejan de hablar de perillas genéricas ("subir Gain ~20") y
dicen qué bloque y qué parámetro del G1X Four mover, con su rango real
("NYC Muff · Sustain: 70 → 90"). Para eso el catálogo del pedal se completa con
los 147 efectos de la lista oficial, y puedes indicar qué bloques tiene tu
patch y en qué valor está cada uno.

## 1. Contexto y problema

- **Problema:** el informe sugiere Gain, Bass, Middle, Treble y Presence en una
  escala 0–100. El pedal no tiene esas perillas sueltas: cada bloque tiene sus
  nombres (SUSTN, MID, PRSNC, Input1) y rangos (10–120, −10–10, 1–30). El
  músico traduce a mano, y R0002 registra dos traducciones hechas al revés.
- **Estado actual:** `catalog/g1x_four.json` es un esqueleto con un ampli de
  ejemplo y ningún código lo lee.
- **Evidencia:** R0002 §4.3 (PR 2) y las capturas de ToneLib Zoom del autor.

## 2. Objetivo y métricas de éxito

Al terminar, el músico puede indicar su patch y recibir cada cambio con bloque,
parámetro, valor actual y valor nuevo, siempre dentro del rango del pedal.

| métrica | valor actual | objetivo | cómo se mide |
|---|---|---|---|
| Efectos de la lista oficial en el catálogo | 0 | 147/147 | `test_catalog_is_complete` |
| Sugerencias con destino en el pedal o motivo de por qué no | 0 % | 100 % | `test_every_control_gets_a_target` |
| Casos correctos de `tonematch evaluate` | 17/17 | 17/17, 0 falsos positivos | `tonematch evaluate` |

## 3. Usuarios

| usuario | qué necesita | qué cambia para él |
|---|---|---|
| Músico | saber qué girar en el pedal | valores reales por bloque |
| Contribuidor | agregar o corregir un efecto | JSON validado por tests |
| Sistema / LLM (F0004), fichas (F0011) | nombres y rangos fiables | un catálogo con versión y datos dudosos marcados |

Depende del equipo: G1 FOUR / G1X FOUR con firmware 2.00.

## 4. Alcance

### 4.1 Incluido

- Catálogo completo: categoría, parámetros, rangos u opciones y qué control
  genérico cumple cada parámetro.
- Lectura y validación del catálogo, y lectura del patch escrito como texto.
- Traducción de cada sugerencia a parámetros reales, con o sin patch.
- `compare --patch`, comando `catalog` y campo "Tu patch" en la web.

### 4.2 Fuera de alcance

- Leer el patch desde el pedal (F0005) o desde archivos de ToneLib (regla 9).
- Convertir segundos de reverb o Hz de modulación a unidades del pedal: Zoom no
  publica la equivalencia.
- Cambiar qué se sugiere: el motor de F0009 no se toca.
- Reglas de armado del patch (L-01 a L-06): son de F0011.

### 4.3 Después (backlog)

- Medir con el pedal la equivalencia de Decay (s) y Rate (Hz).
- Consumo de DSP y memoria por efecto, para avisar si un patch no cabe.
- Formas de EQ por modelo de ampli (hoy son genéricas, F0009).

## 5. Requisitos

| ID | requisito | tipo | prioridad |
|---|---|---|---|
| R-01 | El catálogo DEBE contener los 147 efectos de la lista oficial, con nombre, rango u opciones de cada parámetro. | funcional | Must |
| R-02 | Todo dato no confirmado DEBE llevar `unconfirmed` con el motivo. | funcional | Must |
| R-03 | Un catálogo mal formado DEBE fallar al cargarse, con la ruta del dato. | funcional | Must |
| R-04 | El patch DEBE poder escribirse como `Bloque: Param=valor, … > Bloque`, con los nombres del pedal o de ToneLib, sin distinguir mayúsculas. | funcional | Must |
| R-05 | Un bloque o parámetro desconocido, o un valor fuera de rango, DEBE dar un error claro que sugiera el nombre parecido. | funcional | Must |
| R-06 | Con patch, la EQ y el Gain DEBEN ir al bloque que tiene ese control (ampli antes que drive), en su rango y sin pasarse del tope. | funcional | Must |
| R-07 | Si el control funciona al revés (MdCut), el sentido DEBE invertirse. | funcional | Must |
| R-08 | Si el patch no tiene el control, DEBE decirlo y ofrecer el ampli real o un EQ gráfico. | funcional | Must |
| R-09 | El delay DEBE darse en ms en un bloque cuyo rango lo admita. | funcional | Must |
| R-10 | Sin patch, DEBE nombrar el parámetro real y un bloque posible, sin inventar valores actuales. | funcional | Must |
| R-11 | NO DEBE convertir a unidades que Zoom no publica; se da un paso de prueba y se dice. | funcional | Must |
| R-12 | El aprendizaje de la calibración NO DEBE usar movimientos que no equivalen a los puntos genéricos. | funcional | Must |
| R-13 | El informe sube a `report_version` 0.4. | no funcional | Must |
| R-14 | Sin dependencias nuevas ni red. | no funcional | Must |

## 6. Escenarios y criterios de aceptación

```
R-06 · Escenario: ganancia en un drive
  DADO  el patch "NYC Muff: Sustain=70 > ZNR" y la sugerencia Gain +20
  CUANDO se traduce
  ENTONCES dice NYC Muff · Sustain: 70 → 90

R-06 · Escenario: rango distinto de 0–100
  DADO  FD B-MAN (Bass 10–120) en 60 y la sugerencia Bass +30
  CUANDO se traduce
  ENTONCES el valor nuevo es 93 (30 % de un recorrido de 110)

R-06 · Escenario: tope
  DADO  MS 800 con Gain=95 y la sugerencia Gain +20
  CUANDO se traduce
  ENTONCES dice 95 → 100 y avisa que llega al tope

R-07 · Escenario: MdCut
  DADO  HG THRTTL con MdCut=46 y la sugerencia Middle +20
  CUANDO se traduce
  ENTONCES baja MdCut a 26

R-08 · Escenario: patch sin medios
  DADO  el patch "NYC Muff > ZNR" y la sugerencia Middle +30
  CUANDO se traduce
  ENTONCES dice que el patch no tiene Middle, que lo muevas en el ampli o agregues Gt GEQ7

R-09 · Escenario: el tiempo no cabe
  DADO  SlapBackD (máximo 300 ms) y un delay medido de 375 ms
  CUANDO se traduce
  ENTONCES propone AnalogDly con Time 375 ms

R-05 · Escenario: error de tipeo
  DADO  --patch "NYC Muf"
  CUANDO ejecuto compare
  ENTONCES sale con código 2 y pregunta "¿Quisiste decir NYC Muff?"

R-10 · Escenario: sin patch
  DADO  ningún patch y la sugerencia Middle +30
  CUANDO se traduce
  ENTONCES dice MID del bloque de ampli, +30, sin valor actual
```

## 7. Diseño de la solución

```
cli.py / web ─ texto del patch ─▶ service.py
                                   ├─▶ catalog/loader.py  JSON → Catalog (valida)
                                   ├─▶ catalog/patch.py   texto → bloques con valores
                                   ├─▶ recommend/engine.py   ToneDiff → Suggestion   (sin cambios)
                                   └─▶ recommend/device.py   Suggestion + patch → DeviceTarget
```

- `recommend/device.py` es puro: recibe el catálogo ya cargado (regla 2).
- `catalog/` lee y valida sus datos, pero no decide.
- **Puntos → parámetro:** los puntos genéricos son un porcentaje del recorrido:
  `delta = puntos / 100 × (máx − mín)`.
- Las sugerencias se aplican en orden sobre una copia del patch: la segunda
  parte del valor que dejó la primera.

## 8. Contratos y datos

### 8.1 Interfaz

| comando o función | entrada | salida | errores |
|---|---|---|---|
| `tonematch compare … --patch TEXTO` | cadena en orden | cambios con parámetros reales | 2: patch inválido |
| `tonematch catalog [efecto o categoría]` | — | efectos, parámetros y rangos | 2: no existe |
| `POST /api/compare`, campo `patch` | mismo texto | informe 0.4 | 400: patch inválido |
| `run_comparison(…, patch=)` | texto o `None` | `ComparisonResult.targets` | `PatchError` |

### 8.2 Formatos de datos

| estructura | cambio | versión | compatibilidad |
|---|---|---|---|
| Informe JSON | `suggestions[].device` y `device` en la raíz | 0.4 | solo agrega campos |
| Catálogo | forma nueva | `catalog_version` 1.0 | nadie leía la anterior |

`suggestions[].device`: `status` (`in_patch` · `to_add` · `not_in_patch` ·
`no_patch`), `block`, `changes` (`param`, `label`, `from`, `to`, `delta`,
`range`, `unit`), `text` y `learn_points`.

### 8.3 Entradas y salidas

El catálogo se distribuye con el paquete. La web recuerda el texto del patch en
el navegador (`localStorage`), no en el servidor.

## 9. Interfaz y experiencia de uso

```
$ tonematch compare --mine mia.wav --reference ref.wav \
    --patch "NYC Muff: Sustain=70, Tone=58 > ZNR > FD Spring: Mix=12"

1. **Subir Gain** ~20 puntos [confianza alta]. …
   - En el pedal: NYC Muff · Sustain: 70 → 90
```

En la web, "Tu patch" es un campo opcional en Subir; un error de tipeo se
muestra en la misma tarjeta de error.

## 10. Decisiones

| # | decisión | alternativa descartada | por qué | quién / cuándo |
|---|---|---|---|---|
| 1 | Traducir después del motor | meter el catálogo en `engine.py` | la evaluación de F0009 sigue siendo válida | autor, 2026-12-23 |
| 2 | Nombre del pedal como `id`; el de ToneLib como `label` solo si se vio en una captura | expandir todas las abreviaturas | no inventar nombres. Las expansiones comunes (Volume, Attack) sí se aceptan al escribir el patch | autor, 2026-12-23 |
| 3 | Ampli antes que drive para el Gain | primero en la cadena | R0002: el TS Drive delante de un ampli va con Gain bajo, como empujón | autor, 2026-12-23 |
| 4 | Tone no se usa como Treble | mapearlo como aproximado | en un fuzz mueve también los graves; el ampli o un EQ corrigen mejor | autor, 2026-12-23 |
| 5 | Bloques a agregar: los que no están marcados ★ | Chorus, Gt GEQ | los ★ hay que instalarlos y pueden no caber (R0002) | autor, 2026-12-23 |
| 6 | Cut de UK 30A y MATCH30 sin mapear | tratarlo como Presence inverso | la lista oficial no dice el sentido | autor, 2026-12-23 |

## 11. IA / ML y heurísticas de audio

El motor no cambia. Heurística nueva: paso de prueba del 20 % del recorrido para
Decay, Mix y compresor (`TRIAL_STEP` en `recommend/device.py`), porque no hay
equivalencia publicada. `tonematch evaluate` debe seguir en 17/17.

## 12. Seguridad, derechos y equipo

- Solo nombres y rangos; ningún texto descriptivo ni imagen de Zoom o ToneLib.
- No se escribe al pedal. No se leen formatos de ToneLib.
- El texto del patch se muestra en la UI con `textContent`.

## 13. Riesgos, dependencias y preguntas abiertas

**Fuentes del catálogo**

| dato | fuente | confianza |
|---|---|---|
| Nombres, rangos y opciones | *Effect Types and Parameters* de G1 FOUR / G1X FOUR (Zoom, 2019), leído como texto extraído del PDF | alta |
| Parámetros de 16 bloques y sus nombres en ToneLib | capturas del autor, firmware 2.00 | alta |
| Que el firmware 2.00 no cambió efectos | historial de versiones de Zoom: solo LOOPER y RHYTHM | alta |
| Marca ★ (`guitar_lab`: hay que instalarlo) | deducida de la posición de la estrella en el texto; coincide con las capturas | media |

**Sin confirmar** (marcado en el JSON):

1. SlapBackD · SubDv: las opciones no se leen en el texto (figuras musicales).
2. Dual DLY · TimeA y TimeB: el extremo sincronizado al tempo ("♩ x 6").
3. TheVibe: las fuentes no coinciden en si es ★.
4. Overdrive, BitCrush y DynaDelay: Zoom los publicó entre diciembre de 2025 y
   abril de 2026. No están en la lista oficial, así que figuran sin parámetros
   en `newer_effects` y no se usan en las sugerencias.

| riesgo | impacto | mitigación |
|---|---|---|
| Error de transcripción en un rango | medio | `unconfirmed`, tests de forma y comando `catalog` para revisar contra el pedal |
| El paso de prueba no es audible o es excesivo | bajo | se dice que es de prueba; la siguiente toma corrige |
| Conflicto en `docs/README.md` con el PR 2 | bajo | ambos tocan la fila de F0002; queda la de este PR |

**Preguntas abiertas:** los puntos 1 a 4, que se resuelven mirando el pedal o
ToneLib — autor.

## 14. Plan de implementación

| # | tarea | requisito(s) | estimación | real |
|---|---|---|---|---|
| 1 | Catálogo JSON y carga con validación | R-01, R-02, R-03 | 0,5 d | hecho |
| 2 | Lectura del patch | R-04, R-05 | 0,25 d | hecho |
| 3 | `recommend/device.py` | R-06 a R-12 | 0,5 d | hecho |
| 4 | Servicio, informe 0.4 y CLI | R-13 | 0,25 d | hecho |
| 5 | Web | R-04, R-12 | 0,25 d | hecho |
| 6 | Tests y documentación | todos | 0,25 d | hecho |

Las seis tareas se hicieron en una misma sesión el 2026-12-23; no se midió el
tiempo de cada una.

## 15. Tests

| escenario | test | tipo | archivo |
|---|---|---|---|
| R-01, R-02, R-03 | `test_catalog_*`, `test_unconfirmed_*`, `test_malformed_*` | unitario | `tests/catalog/test_loader.py` |
| R-04, R-05 | `test_*` | unitario | `tests/catalog/test_patch.py` |
| R-06 a R-12 | `test_*` | unitario | `tests/recommend/test_device.py` |
| R-13 | `test_report_includes_device` | integración | `tests/test_service.py` |
| R-05 en CLI, `catalog` | `test_compare_with_patch`, `test_catalog_command` | integración | `tests/test_cli.py` |
| R-04 y R-05 en web | `test_patch_*` | integración | `tests/web/test_server.py` |
| Sin regresión | `test_all_cases_pass` | evaluación (`slow`) | `tests/evaluation/test_evaluation.py` |
| Interfaz | error de tipeo, informe con patch, patch recordado y aprendizaje, a 1280 y 390 px | manual | 2026-12-23, OK |

## 16. Resultado

- **Qué se entregó:** el catálogo con los 147 efectos de la lista oficial, y
  sugerencias que dicen bloque, parámetro y valor nuevo cuando indicas tu
  patch. Sin patch, nombran el parámetro real sin inventar valores.
- **Evaluación:** 17/17 casos, 0 falsos positivos y 3,3 puntos de error medio en
  EQ, igual que antes: el motor no cambió qué sugiere.
- **Diferencias con el plan:** se agregó `value_db` a la sugerencia de EQ
  gráfico, que solo llevaba los dB dentro del texto. De paso, `service.py` deja
  de crear `Segment()` en los argumentos por defecto (aviso B008 de ruff, previo).
- **Deuda técnica:** los cuatro datos sin confirmar de §13; el catálogo no se ha
  contrastado efecto por efecto con el pedal.
- **Docs actualizados:** `README.md`, `CLAUDE.md`, `docs/README.md`,
  `docs/architecture.md`.

## 17. Historial

| fecha | versión | autor | cambio |
|---|---|---|---|
| 2026-12-23 | 0.1 | p.bastian.2021@gmail.com | creado |
| 2026-12-23 | 1.0 | p.bastian.2021@gmail.com | implementada; evaluación 17/17 |
