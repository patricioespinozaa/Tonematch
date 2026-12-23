# Design

## Context

El motivo está en `proposal.md` y los requisitos en `specs/`. La interfaz de F0007
es HTML, CSS y JS sin build, servida por una lista blanca desde `127.0.0.1`.

## Goals / Non-Goals

**Goals:**

- Sonido y cursor sin desfase, con el reloj de Web Audio.
- Las mismas reglas de validación en Python y en el navegador.

**Non-Goals:**

- Evaluar lo que toca el músico o usar la grabación original.
- Endpoints nuevos: la tab nunca llega al servidor.

## Architecture

```
navegador
  index.html  #practicar
  practice.js ── FileReader ──▶ parseTab() ──▶ validateTab() (mismas reglas que Python)
        │                                         │
        │                              errores → tarjeta de error
        ▼
  buildTimeline(): lista de semicorcheas {measure, slot, seconds}
        │
        ├─ renderSection(): SVG de la sección visible
        └─ scheduler (Web Audio): agenda clicks y tonos ~120 ms adelante cada 25 ms;
           requestAnimationFrame lee la cola y mueve el cursor según AudioContext.currentTime

python
  tabs/schema.py  validate_tab(dict) → errores con ruta
  cli.py tab validate ── service.validate_tab()
```

- **Línea de tiempo:** cada compás tiene `len` semicorcheas (16 en 4/4, 8 en
  2/4, 12 en 3/4). El tiempo de cada una es `60 / (control × bpm_compás /
  base_bpm) / 4`.
- **Reloj:** el sonido se agenda con `AudioContext.currentTime`, no con
  `setTimeout`, para que no se desfase. El dibujo solo lee qué evento ya sonó.
- **Una sección a la vez:** se dibuja la sección actual. En "toda la canción",
  la vista cambia sola al pasar de sección.
- **Servidor:** solo sirve `practice.js`, agregado a `STATIC_FILES`. No hay
  endpoint nuevo.
- **Validación doble:** Python (`tabs/schema.py`, con tests) y JS (en el
  navegador, para dar errores sin servidor). Las dos siguen la tabla de "Formatos de datos".
  Un test de Python compara los mensajes con una lista compartida en
  `examples/tabs/invalid/`.

## Contracts and Data

### Interfaz

| comando o función | entrada | salida | errores | consumidor |
|---|---|---|---|---|
| `tonematch tab validate <ruta>… [--json]` | archivos de tab | errores por campo | 1: hay errores | músico, CI |
| `service.validate_tab(data) -> list[Error]` | dict | errores | — | CLI |
| Vista `#practicar` | archivo elegido en el navegador | dibujo y reproducción | tarjeta de error | músico |

Sin cambios en el informe JSON ni en `POST /api/compare`.

### Formatos de datos

| estructura | cambio | versión | compatibilidad |
|---|---|---|---|
| Tab de práctica | nueva | `tab_version` "1.0" | — |
| `STATIC_FILES` del servidor | se agrega `practice.js` | — | — |

Ejemplo con un riff **inventado**:

```json
{
  "tab_version": "1.0",
  "title": "Riff de ejemplo",
  "artist": "tonematch",
  "tuning": ["E", "A", "D", "G", "B", "E"],
  "base_bpm": 90,
  "tracks": [
    { "id": "g1", "name": "Guitarra 1" },
    { "id": "g2", "name": "Guitarra 2" }
  ],
  "sections": [
    { "name": "Intro", "from": 1, "to": 2, "tracks": ["g2", "g1"] },
    { "name": "Riff", "from": 3, "to": 4 }
  ],
  "measures": [
    {
      "number": 3,
      "time": "4/4",
      "bpm": 90,
      "notes": [
        { "track": "g1", "slot": 0, "frets": [[5, "3"], [6, "1"]], "mute": true },
        { "track": "g1", "slot": 2, "frets": [[5, "3"], [6, "1"]], "mute": true },
        { "track": "g1", "slot": 12, "frets": [[5, "5"], [6, "3"]], "legato_next": true },
        { "track": "g1", "slot": 13, "frets": [[5, "3"], [6, "1"]] }
      ]
    }
  ]
}
```

| campo | tipo | obligatorio | notas |
|---|---|---|---|
| `tuning` | 6 textos | sí | de la 6ª a la 1ª (igual que F0011) |
| `base_bpm` | número | sí | tempo de referencia de la tab |
| `tracks[]` | `{id, name}` | sí | al menos una pista |
| `sections[]` | `{name, from, to, tracks?}` | no | sin secciones, toda la tab es una; `tracks` ordena el selector (la primera es la de inicio) |
| `measures[].number` | entero | sí | correlativos desde 1 |
| `measures[].time` | `4/4` · `3/4` · `2/4` | no | por defecto 4/4 |
| `measures[].bpm` | número | no | por defecto, el del compás anterior |
| `notes[].track` | id de pista | sí | |
| `notes[].slot` | entero | sí | semicorchea dentro del compás: 0 a 4·tiempos−1 |
| `notes[].frets` | lista `[cuerda, traste]` | sí | cuerda 1 = la más fina, 6 = la más gruesa; traste como texto (`"13"`, `"x"`) |
| `notes[].mute` | booleano | no | palm mute |
| `notes[].tie` | booleano | no | sigue sonando: se dibuja entre paréntesis y no suena |
| `notes[].grace` | texto | no | nota de adorno antes de la principal |
| `notes[].slide` | `in` · `out_down` · `out_up` | no | `13↘` = `out_down` |
| `notes[].legato_next` | booleano | no | arco hacia la nota siguiente |
| `notes[].vibrato` | booleano | no | |
| `notes[].hint` | texto | no | qué hacer, para la barra de estado |

### Entradas y salidas

| entrada o salida | ubicación | formato | volumen |
|---|---|---|---|
| Tab del usuario | su PC (por ejemplo `~/.tonematch/tabs/`), leída por el navegador | JSON | < 100 KB |
| Tabs de ejemplo | `examples/tabs/` (sintéticas) | JSON | 2 válidas y varias inválidas |
| Preferencias (tempo, casillas) | `localStorage` (`tonematch.practice.v1`) | JSON | < 1 KB |

## User Experience

- **Pantalla:** pestaña "Practicar" junto a Subir, Informe e Iteraciones.
  Arriba, botones de sección; después, controles de reproducción, tempo,
  sonidos y selector de pista; una barra de estado ("Estrofa 1 · compás 10 ·
  tiempo 2 · decí "y" · 2/0 con palm mute"); debajo, la tab.
- **Estados:** sin tab (invitación a cargar un archivo y enlace al formato) ·
  tab inválida (tarjeta con los primeros 5 errores) · lista · tocando ·
  cuenta de entrada ("Preparate: 3") · fin.
- **Colores con significado:** violeta = palm mute, naranja = abierta, gris =
  ligada. Además del color, "P.M." con línea punteada y paréntesis (R-04).
- **Guía para transcribir:** el README de `examples/tabs/` explica cómo pasar
  una tab de Songsterr a este formato a mano: un tiempo = casilleros 0-3,
  4-7, 8-11 y 12-15; dos barras = semicorcheas; galope = casilleros 0, 2 y 3;
  P. M. = `mute`; números chicos = `grace`; `♩ = N` = `bpm`.

## Decisions

| # | decisión | alternativa descartada | por qué | quién / cuándo |
|---|---|---|---|---|
| 1 | La tab se lee en el navegador y no se sube | endpoint de carga | privacidad y derechos: la transcripción no pasa por el servidor | autor, 2026-12-23 |
| 2 | Formato propio en JSON | Guitar Pro o MusicXML | sin dependencias, fácil de escribir a mano y validar; importar queda en backlog | autor, 2026-12-23 |
| 3 | Rejilla de semicorcheas | duraciones libres (tresillos, fusas) | cubre los casos de R0002; los tresillos se agregan en otra versión del formato | autor, 2026-12-23 |
| 4 | Web Audio con osciladores, sin muestras | sonido de guitarra sampleado | sin archivos de audio en el repo y sin red | autor, 2026-12-23 |
| 5 | La vista nueva vive en `web/static/` | aplicación aparte | reutiliza `tonematch serve`; la regla 2 sigue: la web no calcula medidas de audio | autor, 2026-12-23 |
| 6 | SVG generado en JS | canvas | escala bien en móvil y permite clic por nota | autor, 2026-12-23 |
| 7 | Sin tresillos en la versión 1.0 | incluirlos ya | ninguna canción de R0002 los necesita | autor, 2026-12-23 |
| 8 | No se guarda la última posición | guardarla por tab | `localStorage` guarda solo preferencias; se puede sumar sin cambiar el formato | autor, 2026-12-23 |
| 9 | Un compás por fila a 390 px y dos en pantallas anchas | siempre dos | las notas quedarían demasiado juntas para tocarlas | autor, 2026-12-23 |

`CLAUDE.md` regla 2 dice que la interfaz "solo muestra el informe". El
practicador no calcula medidas de audio, pero agrega una responsabilidad
nueva a `web/static/`: se actualizan esa regla y `docs/architecture.md` en el
mismo PR. No hace falta un ADR porque no cambia el principio de capas.

## Audio and Heuristics

N/A: no hay análisis de audio ni modelos. El metrónomo es un oscilador.

## Security, Rights and Gear

- **Derechos de autor:** las transcripciones de canciones reales no se suben
  al repositorio (R-15). Los ejemplos y tests usan riffs inventados.
- **Servicios externos:** ninguno. La tab no sale del navegador.
- **Entrada no confiable:** el archivo de tab se trata como no confiable:
  textos con `textContent`, tamaño máximo de 1 MB y validación antes de
  dibujar.
- **Pedal:** N/A.

## Risks / Trade-offs

| riesgo | impacto | mitigación |
|---|---|---|
| Transcribir a mano es lento | medio | guía de transcripción; importar desde Guitar Pro en backlog |
| Errores de ritmo al transcribir | medio | el reproductor deja escucharlos; el validador revisa casilleros fuera del compás |
| Los navegadores bloquean el audio hasta un gesto | bajo | el contexto de audio se crea al pulsar "Tocar" |
| Desfase en móviles lentos | bajo | el sonido se agenda con el reloj de audio; el dibujo puede atrasarse sin afectar el ritmo |
| Divergencia entre el validador de Python y el de JS | medio | casos inválidos compartidos en `examples/tabs/invalid/` |

**Dependencias:** F0007 (servidor y vistas). No depende de F0011, pero la
ficha podrá enlazar su tab.
