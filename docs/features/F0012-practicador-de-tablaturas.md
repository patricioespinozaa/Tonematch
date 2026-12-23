# F0012 — Practicador de tablaturas: ver la tab, contar el ritmo y repetir partes con metrónomo

| campo | valor |
|---|---|
| **Estado** | `borrador` |
| **Tipo** | feature |
| **Autor** | p.bastian.2021@gmail.com |
| **Revisor** | auto-revisión |
| **Creado** | 2026-12-23 |
| **Última actualización** | 2026-12-23 |
| **Versión del documento** | 0.1 |
| **Módulo** | web · CLI · transversal (nuevo `tabs/`) |
| **Cambio OpenSpec** | N/A |
| **Issue** | — |
| **Rama / PR** | `claude/project-thread-1exo39` |
| **Relacionado** | R0002 §4.4 (origen), F0011 (la ficha puede enlazar su tab), F0007 (interfaz web local), `docs/architecture.md` |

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

Al terminar, el músico puede cargar una tab en el formato de §8.2 y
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

### 4.1 Incluido

- Formato de tab en JSON con `tab_version` (§8.2) y validador
  `tonematch tab validate`.
- Vista `#practicar` en la interfaz web: carga del archivo desde la PC (se
  lee en el navegador, no se sube al servidor).
- Dibujo de la tab: 6 cuerdas con la afinación, dos compases por fila,
  palm mute, notas abiertas, ligadas, notas de adorno, slides y arcos.
- Reproducción: metrónomo y tono por nota, cursor sincronizado, conteo debajo
  de cada nota, cuenta de entrada de 4 clicks.
- Controles: tempo, repetir compás, sección o canción, sin repetir; compás y
  nota anterior/siguiente; clic en una nota o en un compás para empezar ahí;
  atajos de teclado; activar o desactivar el click y el tono por separado.
- Secciones y varias pistas (guitarras) con selector.
- Cambios de tempo y de compás (4/4, 2/4, 3/4) dentro de la canción.
- Dos tabs de ejemplo **sintéticas** (riffs inventados) en `examples/tabs/`.

### 4.2 Fuera de alcance

- Audio de la grabación original (derechos de autor) o sincronización con
  YouTube o Spotify.
- Importar automáticamente desde Songsterr, Ultimate Guitar o Guitar Pro.
- Transcribir audio a tab.
- Evaluar si el músico tocó bien (escuchar el micrófono): sería otra feature
  sobre F0006.
- Editor visual de tabs: la tab se escribe en JSON.

### 4.3 Después (backlog)

- Editor visual mínimo (clic para poner una nota en un casillero).
- Importar archivos Guitar Pro o MusicXML exportados por el propio usuario.
- Pedal de expresión o footswitch como "siguiente compás" (vía MIDI, F0005).
- Subida gradual automática de tempo ("speed trainer").
- Abrir la tab desde la ficha de canción (F0011) con una ruta local.

## 5. Requisitos

| ID | requisito | tipo | prioridad |
|---|---|---|---|
| R-01 | Una tab DEBE ser un JSON con `tab_version`, `title`, `tuning`, `base_bpm`, `tracks` (≥ 1) y `measures` (≥ 1). | funcional | Must |
| R-02 | `tonematch tab validate <ruta>` DEBE informar los errores con la ruta del campo y salir con código distinto de 0 si hay errores. | funcional | Must |
| R-03 | La vista Practicar DEBE cargar la tab con selector o arrastrando el archivo, leerla en el navegador y NO enviarla al servidor. | funcional | Must |
| R-04 | La vista DEBE dibujar la tab con la afinación y distinguir palm mute, abierta y ligada por color **y** por marca (texto "P.M." y paréntesis), no solo por color. | funcional | Must |
| R-05 | Al reproducir, el cursor DEBE moverse por semicorchea sincronizado con el metrónomo y el tono de cada nota, programados con el reloj de Web Audio. | funcional | Must |
| R-06 | Debajo de cada nota DEBE mostrarse la sílaba de conteo ("1", "e", "y", "a") y resaltarse al sonar. | funcional | Must |
| R-07 | DEBE haber repetición por compás, por sección, de toda la canción y sin repetir. | funcional | Must |
| R-08 | DEBE poder irse al compás o a la nota anterior y siguiente, y empezar desde un clic en una nota o compás, también durante la reproducción. | funcional | Must |
| R-09 | El tempo DEBE regularse de 40 a 200 BPM; los cambios de tempo de la tab se aplican en proporción. | funcional | Must |
| R-10 | El click del metrónomo y el tono de las notas DEBEN poder apagarse por separado; la cuenta de entrada siempre suena. | funcional | Should |
| R-11 | Si una sección tiene varias pistas, DEBE haber un selector de pista. | funcional | Should |
| R-12 | Atajos: espacio (tocar/pausa), ← → (nota), Shift + ← → (compás). | funcional | Should |
| R-13 | Sin dependencias nuevas, sin build, sin red; nombres y textos de la tab insertados con `textContent`. | no funcional | Must |
| R-14 | Usable a 390 px de ancho, controles de ≥ 44 px, contraste AA. | no funcional | Should |
| R-15 | El repositorio NO DEBE contener transcripciones de canciones con derechos; los ejemplos y tests usan riffs inventados. | no funcional | Must |

## 6. Escenarios y criterios de aceptación

```
R-02 · Escenario: compás con duración incorrecta
  DADO  un compás 4/4 con una nota en el casillero 16
  CUANDO ejecuto tonematch tab validate
  ENTONCES error "measures[3].notes[2].slot: fuera del compás (0-15)" y código 1

R-02 · Escenario: cuerda inexistente
  DADO  una nota con string 7
  CUANDO valido
  ENTONCES error "…string: debe estar entre 1 y 6"

R-03 · Escenario: la tab no sale del navegador
  DADO  la vista Practicar abierta
  CUANDO cargo mi-tab.json
  ENTONCES no hay ninguna petición al servidor con su contenido y la tab se dibuja

R-03 · Escenario: JSON inválido
  DADO  un archivo que no es JSON
  CUANDO lo cargo
  ENTONCES aparece "No se pudo leer mi-tab.json: no es un JSON válido." y la vista sigue usable

R-05 · Escenario: compás en 2/4 con otro tempo
  DADO  un compás 2/4 con bpm 68 en una tab de base 85 y el control en 60
  CUANDO llega ese compás
  ENTONCES dura 2 tiempos a 48 BPM (60 × 68/85) y el cursor no se desfasa

R-07 · Escenario: repetir el compás
  DADO  "Repetir el compás" y el cursor en el compás 10
  CUANDO toco
  ENTONCES al terminar el compás 10 vuelve a su inicio sin cuenta de entrada nueva

R-08 · Escenario: clic durante la reproducción
  DADO  la reproducción en el compás 9
  CUANDO hago clic en una nota del compás 12
  ENTONCES la reproducción sigue desde esa nota (con cuenta de entrada si está activa)

R-10 · Escenario: solo el ritmo del riff
  DADO  el click apagado y el tono encendido
  CUANDO toco
  ENTONCES suenan los 4 clicks de entrada y después solo los tonos de las notas

R-04 · Escenario: nota ligada
  DADO  una nota con "tie": true
  CUANDO se dibuja y se reproduce
  ENTONCES aparece entre paréntesis, en gris, y no suena el tono

R-13 · Escenario: título con HTML
  DADO  una tab con title "<img src=x onerror=alert(1)>"
  CUANDO la cargo
  ENTONCES el título se ve como texto y no se ejecuta nada
```

## 7. Diseño de la solución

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
  navegador, para dar errores sin servidor). Las dos siguen la tabla de §8.2.
  Un test de Python compara los mensajes con una lista compartida en
  `examples/tabs/invalid/`.

## 8. Contratos y datos

### 8.1 Interfaz

| comando o función | entrada | salida | errores | consumidor |
|---|---|---|---|---|
| `tonematch tab validate <ruta>… [--json]` | archivos de tab | errores por campo | 1: hay errores | músico, CI |
| `service.validate_tab(data) -> list[Error]` | dict | errores | — | CLI |
| Vista `#practicar` | archivo elegido en el navegador | dibujo y reproducción | tarjeta de error | músico |

Sin cambios en el informe JSON ni en `POST /api/compare`.

### 8.2 Formatos de datos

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

### 8.3 Entradas y salidas

| entrada o salida | ubicación | formato | volumen |
|---|---|---|---|
| Tab del usuario | su PC (por ejemplo `~/.tonematch/tabs/`), leída por el navegador | JSON | < 100 KB |
| Tabs de ejemplo | `examples/tabs/` (sintéticas) | JSON | 2 válidas y varias inválidas |
| Preferencias (tempo, casillas) | `localStorage` (`tonematch.practice.v1`) | JSON | < 1 KB |

## 9. Interfaz y experiencia de uso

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

## 10. Decisiones

| # | decisión | alternativa descartada | por qué | quién / cuándo |
|---|---|---|---|---|
| 1 | La tab se lee en el navegador y no se sube | endpoint de carga | privacidad y derechos: la transcripción no pasa por el servidor | autor, 2026-12-23 |
| 2 | Formato propio en JSON | Guitar Pro o MusicXML | sin dependencias, fácil de escribir a mano y validar; importar queda en backlog | autor, 2026-12-23 |
| 3 | Rejilla de semicorcheas | duraciones libres (tresillos, fusas) | cubre los casos de R0002; los tresillos se agregan en otra versión del formato | autor, 2026-12-23 |
| 4 | Web Audio con osciladores, sin muestras | sonido de guitarra sampleado | sin archivos de audio en el repo y sin red | autor, 2026-12-23 |
| 5 | La vista nueva vive en `web/static/` | aplicación aparte | reutiliza `tonematch serve`; la regla 2 sigue: la web no calcula medidas de audio | autor, 2026-12-23 |
| 6 | SVG generado en JS | canvas | escala bien en móvil y permite clic por nota | autor, 2026-12-23 |

`CLAUDE.md` regla 2 dice que la interfaz "solo muestra el informe". El
practicador no calcula medidas de audio, pero agrega una responsabilidad
nueva a `web/static/`: se actualizan esa regla y `docs/architecture.md` en el
mismo PR. No hace falta un ADR porque no cambia el principio de capas.

## 11. IA / ML y heurísticas de audio

N/A: no hay análisis de audio ni modelos. El metrónomo es un oscilador.

## 12. Seguridad, derechos y equipo

- **Derechos de autor:** las transcripciones de canciones reales no se suben
  al repositorio (R-15). Los ejemplos y tests usan riffs inventados.
- **Servicios externos:** ninguno. La tab no sale del navegador.
- **Entrada no confiable:** el archivo de tab se trata como no confiable:
  textos con `textContent`, tamaño máximo de 1 MB y validación antes de
  dibujar.
- **Pedal:** N/A.

## 13. Riesgos, dependencias y preguntas abiertas

| riesgo | impacto | mitigación |
|---|---|---|
| Transcribir a mano es lento | medio | guía de transcripción; importar desde Guitar Pro en backlog |
| Errores de ritmo al transcribir | medio | el reproductor deja escucharlos; el validador revisa casilleros fuera del compás |
| Los navegadores bloquean el audio hasta un gesto | bajo | el contexto de audio se crea al pulsar "Tocar" |
| Desfase en móviles lentos | bajo | el sonido se agenda con el reloj de audio; el dibujo puede atrasarse sin afectar el ritmo |
| Divergencia entre el validador de Python y el de JS | medio | casos inválidos compartidos en `examples/tabs/invalid/` |

**Dependencias:** F0007 (servidor y vistas). No depende de F0011, pero la
ficha podrá enlazar su tab.

**Preguntas abiertas:**

1. ¿Agregar tresillos en la versión 1.0 del formato o esperar a una canción
   que los necesite? — autor.
2. ¿Guardar la última posición de práctica por tab en `localStorage`? —
   autor.

## 14. Plan de implementación

| # | tarea | requisito(s) | estimación | real |
|---|---|---|---|---|
| 1 | `tabs/schema.py`, `tab validate` y tests con casos inválidos | R-01, R-02 | 0,5 d | |
| 2 | Tabs de ejemplo sintéticas y README de transcripción | R-15 | 0,25 d | |
| 3 | Vista `#practicar`: carga, validación en JS y errores | R-03, R-13 | 0,5 d | |
| 4 | Dibujo SVG de secciones, notas y marcas | R-04, R-06, R-11 | 0,5 d | |
| 5 | Línea de tiempo, scheduler Web Audio y cursor | R-05, R-09, R-10 | 0,5 d | |
| 6 | Repetición, navegación, clic y atajos | R-07, R-08, R-12 | 0,5 d | |
| 7 | Prueba en navegador a 1280 y 390 px; `CLAUDE.md` y `architecture.md` | R-14 | 0,25 d | |

**Iteraciones:**

| iteración | entrega | terminada cuando |
|---|---|---|
| 1 | formato, validador y vista que dibuja (tareas 1-4) | las tabs de ejemplo se ven bien sin reproducir |
| 2 | reproducción y controles (tareas 5-7) | todos los escenarios de §6 pasan en la prueba manual |

## 15. Tests

| escenario (sección 6) | test | tipo | archivo |
|---|---|---|---|
| R-01 tab mínima | `test_minimal_tab_is_valid` | unitario | `tests/tabs/test_schema.py` |
| R-02 casillero fuera del compás | `test_slot_outside_measure` | unitario | `tests/tabs/test_schema.py` |
| R-02 cuerda inexistente | `test_string_out_of_range` | unitario | `tests/tabs/test_schema.py` |
| R-02 casos compartidos | `test_invalid_examples_report_expected_errors` (parametrizado) | unitario | `tests/tabs/test_schema.py` |
| R-15 ejemplos sintéticos válidos | `test_examples_validate` | integración | `tests/tabs/test_examples.py` |
| Servidor sirve `practice.js` | `test_practice_asset_is_served` | integración | `tests/web/test_server.py` |
| R-03 a R-14 | flujo completo en navegador a 1280 y 390 px: cargar, tocar, loop, navegar, 2/4, pista, título con HTML | manual | — |

## 16. Resultado

Pendiente.

## 17. Historial

| fecha | versión | autor | cambio |
|---|---|---|---|
| 2026-12-23 | 0.1 | p.bastian.2021@gmail.com | creado a partir de R0002 y del prototipo de práctica |
