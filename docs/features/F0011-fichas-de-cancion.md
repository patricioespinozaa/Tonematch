# F0011 — Fichas de canción: guardar, validar y repetir la configuración de una canción

| campo | valor |
|---|---|
| **Estado** | `borrador` |
| **Tipo** | feature |
| **Autor** | p.bastian.2021@gmail.com |
| **Revisor** | auto-revisión |
| **Creado** | 2026-12-23 |
| **Última actualización** | 2026-12-23 |
| **Versión del documento** | 0.1 |
| **Módulo** | catálogo · CLI · transversal (nuevo `songs/`) |
| **Cambio OpenSpec** | N/A |
| **Issue** | — |
| **Rama / PR** | `claude/project-thread-1exo39` |
| **Relacionado** | R0002 (origen), F0002 (catálogo), F0012 (practicador), F0013 (reservado: la ficha como punto de partida de la comparación), `docs/architecture.md` |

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

### 4.1 Incluido

- Formato de ficha en JSON con `song_version` (ver §8.2).
- Módulo `songs/`: modelo, lectura y escritura, validación de forma y reglas
  de armado (avisos).
- Comandos `tonematch song new | list | show | validate`.
- Plantilla de ficha y seis fichas de ejemplo en `examples/songs/`, a partir
  de R0002.
- Sección en `README.md` con el flujo para agregar una canción.

### 4.2 Fuera de alcance

- Escribir el patch al pedal (F0005, con respaldo y dry-run por regla 9).
- Leer o importar archivos de ToneLib (regla 9: no se usan formatos
  propietarios).
- Traducir automáticamente el equipo original a bloques del pedal: la ficha
  registra la decisión, no la toma.
- Guardar audio, letras o tablaturas dentro de la ficha (regla 5). La tab va
  aparte y fuera del repo (F0012).
- Vista de fichas en la interfaz web.

### 4.3 Después (backlog)

- Vista de fichas en `tonematch serve`, junto al informe.
- Usar la ficha como punto de partida de `compare` y volcar a la ficha lo
  marcado como "Aplicado" (F0013, reservado).
- Validar rangos reales de cada parámetro con el catálogo, cuando F0002 esté
  completo. Hasta entonces solo se validan nombres de bloque conocidos.
- Exportar la ficha a Markdown o PDF para imprimir.

## 5. Requisitos

| ID | requisito | tipo | prioridad |
|---|---|---|---|
| R-01 | Una ficha DEBE ser un JSON con `song_version`, `title`, `artist`, `tuning` y al menos un elemento en `patches`. | funcional | Must |
| R-02 | `tonematch song new <slug>` DEBE crear una ficha desde la plantilla en la carpeta de fichas y NO DEBE sobrescribir una existente. | funcional | Must |
| R-03 | `tonematch song list` DEBE listar las fichas con título, artista, afinación y memorias del pedal usadas. | funcional | Should |
| R-04 | `tonematch song show <slug>` DEBE mostrar en Markdown el ampli, la cadena en orden con sus parámetros y los ajustes finos de cada patch. | funcional | Must |
| R-05 | `tonematch song validate <slug\|ruta>` DEBE informar cada error con la ruta del campo (p. ej. `patches[0].chain[2].params`) y salir con código distinto de 0 si hay errores. | funcional | Must |
| R-06 | La validación DEBE aplicar las reglas de armado L-01 a L-05 de R0002 como **avisos** (no errores), con su identificador y una explicación. | funcional | Must |
| R-07 | Una ficha DEBE admitir varios patches (por sección, como intro y riff, o variantes A/B), cada uno con su propia configuración de ampli. | funcional | Must |
| R-08 | `tuning` DEBE tener 6 notas, de la 6ª a la 1ª cuerda. Sostenidos y bemoles equivalentes (D# = Eb) DEBEN aceptarse como iguales. | funcional | Must |
| R-09 | El esquema DEBE ser cerrado: un campo desconocido es error. Así una ficha no puede llevar letras, tabs ni audio embebidos. | no funcional | Must |
| R-10 | La carpeta de fichas DEBE ser `~/.tonematch/songs/` por defecto, configurable con `--dir` o `TONEMATCH_SONGS_DIR`. | funcional | Should |
| R-11 | Sin dependencias nuevas (stdlib: `json`, `dataclasses`). | no funcional | Must |
| R-12 | Un aviso PUEDE silenciarse por patch con `lint_ignore` y un motivo obligatorio. | funcional | Should |
| R-13 | La validación PUEDE sugerir el tiempo de delay en ms según el tempo (L-06), solo como información. | funcional | Could |

## 6. Escenarios y criterios de aceptación

```
R-01 · Escenario: ficha mínima válida
  DADO  una ficha con song_version, title, artist, tuning y un patch con cadena vacía
  CUANDO ejecuto tonematch song validate
  ENTONCES sale con código 0 y dice "Ficha válida"

R-02 · Escenario: no sobrescribir
  DADO  que ya existe ~/.tonematch/songs/r-u-mine.json
  CUANDO ejecuto tonematch song new r-u-mine
  ENTONCES sale con código 2, dice "Ya existe una ficha r-u-mine" y no toca el archivo

R-04 · Escenario: mostrar una ficha con dos patches
  DADO  la ficha de ejemplo de Call Me Little Sunshine (intro y riff)
  CUANDO ejecuto tonematch song show call-me-little-sunshine
  ENTONCES veo dos secciones, cada una con la tabla del ampli y la cadena en orden

R-05 · Escenario: falta un campo obligatorio
  DADO  una ficha sin "artist"
  CUANDO la valido
  ENTONCES el error dice "artist: campo obligatorio" y el código de salida es 1

R-06 · L-01 · Escenario: dos etapas de ampli
  DADO  un patch con un bloque de categoría amp_sim y amp.channel = "Drive"
  CUANDO lo valido
  ENTONCES aparece el aviso L-01 sugiriendo pasar el ampli a Clean, y el código es 0

R-06 · L-02 · Escenario: gate antes de la ganancia
  DADO  la cadena ZNR → NYC Muff
  CUANDO la valido
  ENTONCES aparece el aviso L-02 ("el ZNR va después de la última etapa de ganancia")

R-06 · L-02 · Escenario: gate bien ubicado
  DADO  la cadena NYC Muff → ZNR → FD Spring
  CUANDO la valido
  ENTONCES no aparece L-02

R-06 · L-03 · Escenario: dos modulaciones
  DADO  la cadena NYC Muff → Phaser → VinFLNGR
  CUANDO la valido
  ENTONCES aparece el aviso L-03

R-06 · L-04 · Escenario: detección del gate
  DADO  un ZNR con Detect = "EFXIN" después de un drive
  CUANDO lo valido
  ENTONCES aparece el aviso L-04 sugiriendo GTRIN

R-06 · L-05 · Escenario: demasiados bloques
  DADO  un patch con 6 bloques
  CUANDO lo valido
  ENTONCES aparece el aviso L-05 ("el G1X Four admite hasta 5 efectos por patch")

R-08 · Escenario: bemoles y sostenidos
  DADO  tuning ["Eb","Ab","Db","Gb","Bb","Eb"] y otra ficha con ["D#","G#","C#","F#","A#","D#"]
  CUANDO las comparo con song list
  ENTONCES ambas muestran "medio tono abajo"

R-09 · Escenario: campo desconocido
  DADO  una ficha con un campo "lyrics"
  CUANDO la valido
  ENTONCES error "lyrics: campo no admitido"

R-12 · Escenario: aviso silenciado sin motivo
  DADO  lint_ignore con L-01 y sin "reason"
  CUANDO la valido
  ENTONCES error "lint_ignore[0].reason: campo obligatorio"
```

## 7. Diseño de la solución

```
cli.py song …  ──▶ service.py (create_song, load_song, validate_song, list_songs)
                        │
                        ├─▶ songs/io.py      leer/escribir JSON, carpeta de fichas
                        ├─▶ songs/model.py   dataclasses + validación de forma
                        ├─▶ songs/lint.py    reglas L-01…L-06 → lista de Warning
                        ├─▶ songs/blocks.py  bloques conocidos y su rol (hasta F0002)
                        └─▶ songs/render.py  ficha → Markdown para "show"
```

- **Rol de cada bloque.** Las reglas no miran nombres sueltos sino roles:
  `dynamics`, `gate`, `gain`, `amp_sim`, `cabinet`, `modulation`, `delay` y
  `reverb`. `songs/blocks.py` mapea nombre → rol con los bloques de R0002
  (§4.3). Cuando exista el catálogo de F0002, el rol se lee de ahí y
  `blocks.py` desaparece.
- **Bloque desconocido:** no es error. Se acepta con aviso informativo y queda
  fuera de las reglas que dependen del rol (salvo L-05, que solo cuenta).
- **Sin trabajo pesado:** todo es lectura de JSON y reglas puras.

## 8. Contratos y datos

### 8.1 Interfaz

| comando o función | entrada | salida | errores | consumidor |
|---|---|---|---|---|
| `tonematch song new <slug> [--dir]` | slug en minúsculas con guiones | crea `<dir>/<slug>.json` desde la plantilla | 2: ya existe, slug inválido | músico |
| `tonematch song list [--dir]` | — | tabla: slug, título, artista, afinación, memorias | — | músico |
| `tonematch song show <slug\|ruta> [--dir]` | — | Markdown por patch | 1: no existe o no es válida | músico |
| `tonematch song validate <slug\|ruta>… [--json]` | una o más fichas | errores y avisos; con `--json`, lista de objetos `{file, level, rule, path, message}` | 1: hay errores | músico, CI |
| `service.validate_song(data) -> ValidationResult` | dict | `errors`, `warnings` | — | CLI, F0013, futura web |

### 8.2 Formatos de datos

| estructura | cambio | versión | compatibilidad |
|---|---|---|---|
| Ficha de canción | nueva | `song_version` "1.0" | — |

```json
{
  "song_version": "1.0",
  "title": "R U Mine?",
  "artist": "Arctic Monkeys",
  "tuning": ["E", "A", "D", "G", "B", "E"],
  "tempo": [{ "from_measure": 1, "bpm": 97 }],
  "sources": [
    { "url": "https://…", "note": "equipo usado en la grabación" }
  ],
  "patches": [
    {
      "id": "riff",
      "name": "R U Mine",
      "slot": 52,
      "role": "toda la canción",
      "pickup": "puente",
      "amp": {
        "model": "Freeman GA-20RT",
        "channel": "Clean",
        "controls": { "Gain": 2, "Bass": 7, "Middle": 4, "Treble": 6, "Reverb": 1 }
      },
      "chain": [
        { "block": "NYC Muff", "params": { "Sustain": 70, "Tone": 58, "Balance": 100, "Volume": 55 } },
        { "block": "ZNR", "params": { "Detect": "GTRIN", "Depth": 100, "Threshold": 50, "Decay": 15 } },
        { "block": "FD Spring", "params": { "Color": 0, "Lo": 60, "Hi": 70, "Mix": 12 } }
      ],
      "tweaks": [
        { "if": "suena embarrado", "then": "Sustain 65 y Bass del ampli en 6" }
      ],
      "lint_ignore": []
    }
  ],
  "technique": ["Bajar el volumen de la guitarra a 7-8 para controlar el fuzz"],
  "status": { "patch_saved": true, "tested_with_recording": true }
}
```

| campo | tipo | obligatorio | notas |
|---|---|---|---|
| `song_version` | texto | sí | "1.0" |
| `title`, `artist` | texto | sí | |
| `tuning` | 6 textos | sí | de la 6ª a la 1ª; notas A–G con `#` o `b` opcional |
| `tempo` | lista `{from_measure, bpm}` | no | los cambios de tempo, en orden |
| `sources` | lista `{url, note}` | no | solo enlaces |
| `patches[].id` | texto | sí | único dentro de la ficha |
| `patches[].slot` | entero 0–99 | no | memoria del pedal |
| `patches[].amp.channel` | `Clean` · `Drive` | sí | |
| `patches[].amp.controls` | objeto nombre → número | sí | libre según el ampli |
| `patches[].chain[]` | `{block, params}` | sí (puede estar vacía) | en orden de señal |
| `patches[].chain[].params` | objeto nombre → número o texto | sí | `Detect: "GTRIN"`, `Tail: "On"` |
| `patches[].tweaks[]` | `{if, then}` | no | ajustes finos |
| `patches[].lint_ignore[]` | `{rule, reason}` | no | R-12 |
| `technique` | lista de textos | no | |
| `status` | objeto de booleanos | no | |

### 8.3 Entradas y salidas

| entrada o salida | ubicación | formato | volumen |
|---|---|---|---|
| Fichas del usuario | `~/.tonematch/songs/` (o `--dir`) | JSON | < 10 KB cada una |
| Fichas de ejemplo | `examples/songs/` en el repo | JSON | 6 archivos |
| Plantilla | `src/tonematch/songs/template.json` | JSON | 1 archivo |

## 9. Interfaz y experiencia de uso

```
$ tonematch song validate ~/.tonematch/songs/delusions-of-saviour.json
delusions-of-saviour.json · patch "b-ms800"
  aviso L-01  amp.channel es "Drive" y la cadena tiene MS 800 (simulador de ampli).
              Dos etapas de ampli suelen sonar embarradas: pasa el ampli a Clean.
Ficha válida con 1 aviso.
```

```
$ tonematch song show r-u-mine
# R U Mine? · Arctic Monkeys
Afinación estándar · 97 BPM

## Patch 52 · R U Mine (toda la canción) · pastilla del puente
| ampli Freeman GA-20RT | Clean · Gain 2 · Bass 7 · Middle 4 · Treble 6 · Reverb 1 |
1. NYC Muff   Sustain 70 · Tone 58 · Balance 100 · Volume 55
2. ZNR        Detect GTRIN · Depth 100 · Threshold 50 · Decay 15
3. FD Spring  Color 0 · Lo 60 · Hi 70 · Mix 12
Si suena embarrado → Sustain 65 y Bass del ampli en 6
```

- **Mensajes:** en español, con la ruta del campo y qué hacer. Los avisos
  explican por qué (texto de R0002 §4.2).
- **Vocabulario:** los nombres de bloque y parámetro son los que muestra
  ToneLib Zoom, para copiarlos sin traducir.

## 10. Decisiones

| # | decisión | alternativa descartada | por qué | quién / cuándo |
|---|---|---|---|---|
| 1 | JSON | YAML o TOML | stdlib, mismo formato que el informe y el catálogo | autor, 2026-12-23 |
| 2 | Las reglas de armado son avisos, no errores | bloquear la ficha | son heurísticas de oído (R0002); hay casos válidos para romperlas | autor, 2026-12-23 |
| 3 | Reglas por rol del bloque | reglas por nombre | sobreviven a bloques nuevos y pasan al catálogo de F0002 sin reescribirse | autor, 2026-12-23 |
| 4 | Fichas del usuario fuera del repo; ejemplos dentro | todo en el repo | las fichas son datos personales; los ejemplos sirven de documentación y de test | autor, 2026-12-23 |
| 5 | Esquema cerrado | aceptar campos extra | evita que se cuelen letras, tabs o audio (regla 5) y errores de tipeo | autor, 2026-12-23 |
| 6 | Ampli real con controles libres | esquema fijo del Freeman | otros usuarios tienen otros amplis | autor, 2026-12-23 |
| 7 | No leer formatos de ToneLib | importar patches desde ToneLib | regla 9 de `CLAUDE.md` | autor, 2026-12-23 |

## 11. IA / ML y heurísticas de audio

- **Componente:** reglas de armado L-01 a L-06 (heurísticas, sin audio).
- **Versión:** `LINT_VERSION = "1.0"` al inicio de `songs/lint.py`, y la
  lista de reglas con su id. Cambiar una regla sube la versión y se anota en
  §17.
- **Evaluación:** cada regla tiene un caso que la dispara y uno que no
  (§15). Las seis fichas de ejemplo no deben dar avisos sin `lint_ignore`
  justificado.
- **Costo y límites:** despreciable.
- **Reproducibilidad:** `pytest tests/songs`.
- **Sin impacto en `tonematch evaluate`:** no toca `analysis/` ni `recommend/`.

## 12. Seguridad, derechos y equipo

- **Derechos de autor:** la ficha solo guarda valores propios y enlaces. El
  esquema cerrado (R-09) impide embeber letras, tabs o audio.
- **Servicios externos:** ninguno.
- **Secretos:** N/A.
- **Pedal:** no se escribe al dispositivo.
- **Marcas:** los nombres de bloques son los que muestra el editor; se usan
  como referencia, igual que en el catálogo.

## 13. Riesgos, dependencias y preguntas abiertas

| riesgo | impacto | mitigación |
|---|---|---|
| Los nombres de bloques cambian con el firmware | medio | guardar `firmware` opcional en la ficha; el bloque desconocido es aviso, no error |
| Reglas demasiado estrictas que molestan | bajo | avisos con `lint_ignore` y motivo |
| Duplicación con el catálogo de F0002 | medio | `songs/blocks.py` es temporal y se reemplaza al completar F0002 |
| Valores de oído que no sirven en otro equipo | medio | la ficha dice para qué equipo es (`amp.model`, pastilla); F0013 la afina con tonematch |

**Dependencias:** ninguna bloqueante. F0002 mejora la validación de rangos.

**Preguntas abiertas:**

1. ¿Guardar el firmware del pedal en la ficha como obligatorio? — autor.
2. ¿La ficha debe guardar también el último informe de comparación o solo
   enlazarlo? — autor (se resuelve en F0013).

## 14. Plan de implementación

| # | tarea | requisito(s) | estimación | real |
|---|---|---|---|---|
| 1 | `songs/model.py`: dataclasses y validación de forma con rutas de campo | R-01, R-07, R-08, R-09 | 0,5 d | |
| 2 | `songs/io.py`: carpeta de fichas, lectura y escritura, plantilla | R-02, R-10 | 0,25 d | |
| 3 | `songs/blocks.py` con los bloques de R0002 y su rol | R-06 | 0,25 d | |
| 4 | `songs/lint.py`: L-01 a L-05 y `lint_ignore` | R-06, R-12 | 0,5 d | |
| 5 | `songs/render.py` y comandos `song new/list/show/validate` vía `service.py` | R-02 a R-05 | 0,5 d | |
| 6 | Seis fichas de ejemplo en `examples/songs/` | métrica 1 | 0,25 d | |
| 7 | L-06 (sugerencia de delay por tempo) | R-13 | 0,25 d | |
| 8 | README y `docs/architecture.md` | — | 0,25 d | |

**Iteraciones:**

| iteración | entrega | terminada cuando |
|---|---|---|
| 1 | formato, validación y `show` (tareas 1, 2, 5 parcial) | las 6 fichas de ejemplo validan sin errores |
| 2 | reglas de armado (tareas 3, 4, 7) | L-01 a L-05 con test positivo y negativo |

## 15. Tests

| escenario (sección 6) | test | tipo | archivo |
|---|---|---|---|
| R-01 ficha mínima | `test_minimal_sheet_is_valid` | unitario | `tests/songs/test_model.py` |
| R-05 campo faltante | `test_missing_field_reports_path` | unitario | `tests/songs/test_model.py` |
| R-08 bemoles | `test_flats_and_sharps_are_equivalent` | unitario | `tests/songs/test_model.py` |
| R-09 campo desconocido | `test_unknown_field_is_error` | unitario | `tests/songs/test_model.py` |
| R-02 no sobrescribir | `test_new_does_not_overwrite` | integración | `tests/songs/test_io.py` |
| R-06 L-01 a L-05 | `test_rule_<id>_triggers` y `test_rule_<id>_passes` | unitario | `tests/songs/test_lint.py` |
| R-12 motivo obligatorio | `test_lint_ignore_requires_reason` | unitario | `tests/songs/test_lint.py` |
| R-04 dos patches | `test_show_renders_each_patch_in_chain_order` | unitario | `tests/songs/test_render.py` |
| Fichas de ejemplo | `test_examples_validate` (parametrizado) | integración | `tests/songs/test_examples.py` |
| CLI | `test_song_commands_exit_codes` | integración | `tests/test_cli.py` |

## 16. Resultado

Pendiente.

## 17. Historial

| fecha | versión | autor | cambio |
|---|---|---|---|
| 2026-12-23 | 0.1 | p.bastian.2021@gmail.com | creado a partir de R0002 |
