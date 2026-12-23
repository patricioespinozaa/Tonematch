# Proposal

Registro de la feature: [F0012](../../../docs/features/F0012-practicador-de-tablaturas.md).

## Why

Con el tono ya armado, lo difícil es tocar la parte: leer el ritmo, saber qué
notas van con palm mute y contar el galope. Un prototipo hecho para una canción
resolvió esas dudas mejor que las explicaciones en texto (R0002 §4.4), y los
sitios de tabs cobran por la velocidad lenta y la repetición.

## What Changes

- Formato de tab en JSON con `tab_version` (ver `design.md`) y validador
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

**Fuera de alcance**

- Audio de la grabación original (derechos de autor) o sincronización con
  YouTube o Spotify.
- Importar automáticamente desde Songsterr, Ultimate Guitar o Guitar Pro.
- Transcribir audio a tab.
- Evaluar si el músico tocó bien (escuchar el micrófono): sería otra feature
  sobre F0006.
- Editor visual de tabs: la tab se escribe en JSON.

**Después**

- Editor visual mínimo (clic para poner una nota en un casillero).
- Importar archivos Guitar Pro o MusicXML exportados por el propio usuario.
- Pedal de expresión o footswitch como "siguiente compás" (vía MIDI, F0005).
- Subida gradual automática de tempo ("speed trainer").
- Abrir la tab desde la ficha de canción (F0011) con una ruta local.

## Capabilities

### New Capabilities

- `tab-format`: formato JSON de una tab de práctica y su validación.
- `tab-practice`: vista para leer, escuchar y repetir una tab con metrónomo.

### Modified Capabilities

Ninguna. Todavía no hay specs vigentes para la interfaz web (F0007 es anterior
a OpenSpec).

## Impact

- **Código nuevo:** `src/tonematch/tabs/`, `web/static/practice.js`,
  `examples/tabs/`, `tests/tabs/`.
- **Código modificado:** `cli.py` (`tab validate`), `service.py`, la lista
  blanca de `web/server.py`, `index.html` y `app.css`.
- **Reglas:** se ajusta la regla 2 de `CLAUDE.md`, que hoy dice que la web solo
  muestra el informe, y `docs/architecture.md`.
- **Dependencias:** ninguna nueva. No cambia `POST /api/compare`.
