# Design

## Context

El motivo está en `proposal.md` y los requisitos en `specs/`. Hoy `tonematch` no
guarda nada por canción. `cli.py` y la web pasan por `service.py`, y las capas
de `analysis/` y `recommend/` no se tocan.

## Goals / Non-Goals

**Goals:**

- Un formato estable y versionado que se pueda validar sin el pedal.
- Reglas como funciones puras, fáciles de agregar y probar.

**Non-Goals:**

- Validar rangos de parámetros: depende del catálogo de F0002.
- Definir la vista web de fichas. La propuesta visual es exploratoria hasta que
  se agregue a los requisitos.

## Architecture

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
  §4.3. Cuando exista el catálogo de F0002, el rol se lee de ahí y
  `blocks.py` desaparece.
- **Bloque desconocido:** no es error. Se acepta con aviso informativo y queda
  fuera de las reglas que dependen del rol (salvo L-05, que solo cuenta).
- **Sin trabajo pesado:** todo es lectura de JSON y reglas puras.

## Contracts and Data

### Interfaz

| comando o función | entrada | salida | errores | consumidor |
|---|---|---|---|---|
| `tonematch song new <slug> [--dir]` | slug en minúsculas con guiones | crea `<dir>/<slug>.json` desde la plantilla | 2: ya existe, slug inválido | músico |
| `tonematch song list [--dir]` | — | tabla: slug, título, artista, afinación, memorias | — | músico |
| `tonematch song show <slug\|ruta> [--dir]` | — | Markdown por patch | 1: no existe o no es válida | músico |
| `tonematch song validate <slug\|ruta>… [--json]` | una o más fichas | errores y avisos; con `--json`, lista de objetos `{file, level, rule, path, message}` | 1: hay errores | músico, CI |
| `service.validate_song(data) -> ValidationResult` | dict | `errors`, `warnings` | — | CLI, F0013, futura web |

### Formatos de datos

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
| `firmware` | texto | no | versión del pedal con la que se armó |
| `technique` | lista de textos | no | |
| `status` | objeto de booleanos | no | |

### Entradas y salidas

| entrada o salida | ubicación | formato | volumen |
|---|---|---|---|
| Fichas del usuario | `~/.tonematch/songs/` (o `--dir`) | JSON | < 10 KB cada una |
| Fichas de ejemplo | `examples/songs/` en el repo | JSON | 6 archivos |
| Plantilla | `src/tonematch/songs/template.json` | JSON | 1 archivo |

## User Experience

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

## Decisions

| # | decisión | alternativa descartada | por qué | quién / cuándo |
|---|---|---|---|---|
| 1 | JSON | YAML o TOML | stdlib, mismo formato que el informe y el catálogo | autor, 2026-12-23 |
| 2 | Las reglas de armado son avisos, no errores | bloquear la ficha | son heurísticas de oído (R0002); hay casos válidos para romperlas | autor, 2026-12-23 |
| 3 | Reglas por rol del bloque | reglas por nombre | sobreviven a bloques nuevos y pasan al catálogo de F0002 sin reescribirse | autor, 2026-12-23 |
| 4 | Fichas del usuario fuera del repo; ejemplos dentro | todo en el repo | las fichas son datos personales; los ejemplos sirven de documentación y de test | autor, 2026-12-23 |
| 5 | Esquema cerrado | aceptar campos extra | evita que se cuelen letras, tabs o audio (regla 5) y errores de tipeo | autor, 2026-12-23 |
| 6 | Ampli real con controles libres | esquema fijo del Freeman | otros usuarios tienen otros amplis | autor, 2026-12-23 |
| 7 | No leer formatos de ToneLib | importar patches desde ToneLib | regla 9 de `CLAUDE.md` | autor, 2026-12-23 |
| 8 | `firmware` es opcional | obligatorio | una ficha sirve aunque no se sepa la versión; un bloque desconocido ya da aviso | autor, 2026-12-23 |

## Audio and Heuristics

- **Componente:** reglas de armado L-01 a L-06 (heurísticas, sin audio).
- **Versión:** `LINT_VERSION = "1.0"` al inicio de `songs/lint.py`, y la
  lista de reglas con su id. Cambiar una regla sube la versión y se anota en
  el historial de F0011.
- **Evaluación:** cada regla tiene un caso que la dispara y uno que no
  (ver `tasks.md`). Las seis fichas de ejemplo no deben dar avisos sin `lint_ignore`
  justificado.
- **Costo y límites:** despreciable.
- **Reproducibilidad:** `pytest tests/songs`.
- **Sin impacto en `tonematch evaluate`:** no toca `analysis/` ni `recommend/`.

## Security, Rights and Gear

- **Derechos de autor:** la ficha solo guarda valores propios y enlaces. El
  esquema cerrado (R-09) impide embeber letras, tabs o audio.
- **Servicios externos:** ninguno.
- **Secretos:** N/A.
- **Pedal:** no se escribe al dispositivo.
- **Marcas:** los nombres de bloques son los que muestra el editor; se usan
  como referencia, igual que en el catálogo.

## Risks / Trade-offs

| riesgo | impacto | mitigación |
|---|---|---|
| Los nombres de bloques cambian con el firmware | medio | guardar `firmware` opcional en la ficha; el bloque desconocido es aviso, no error |
| Reglas demasiado estrictas que molestan | bajo | avisos con `lint_ignore` y motivo |
| Duplicación con el catálogo de F0002 | medio | `songs/blocks.py` es temporal y se reemplaza al completar F0002 |
| Valores de oído que no sirven en otro equipo | medio | la ficha dice para qué equipo es (`amp.model`, pastilla); F0013 la afina con tonematch |

**Dependencias:** ninguna bloqueante. F0002 mejora la validación de rangos.

## Open Questions

- ¿La ficha guarda el último informe de comparación o solo lo enlaza? Se decide
  en F0013 y no cambia este formato.
