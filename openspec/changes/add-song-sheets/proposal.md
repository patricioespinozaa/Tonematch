# Proposal

Registro de la feature: [F0011](../../../docs/features/F0011-fichas-de-cancion.md).

## Why

La configuración de cada canción vive en capturas, notas y conversaciones: el
ampli no guarda presets y el patch del pedal no dice de dónde salió cada valor.
Al pasar a otra canción se repiten los mismos errores (R0002: dos parámetros
sugeridos al revés, ruido por apilar ganancia, gate mal ubicado).

## What Changes

- Formato de ficha en JSON con `song_version` (ver `design.md`).
- Módulo `songs/`: modelo, lectura y escritura, validación de forma y reglas
  de armado (avisos).
- Comandos `tonematch song new | list | show | validate`.
- Plantilla de ficha y seis fichas de ejemplo en `examples/songs/`, a partir
  de R0002.
- Sección en `README.md` con el flujo para agregar una canción.

**Fuera de alcance**

- Escribir el patch al pedal (F0005, con respaldo y dry-run por regla 9).
- Leer o importar archivos de ToneLib (regla 9: no se usan formatos
  propietarios).
- Traducir automáticamente el equipo original a bloques del pedal: la ficha
  registra la decisión, no la toma.
- Guardar audio, letras o tablaturas dentro de la ficha (regla 5). La tab va
  aparte y fuera del repo (F0012).
- Vista de fichas en la interfaz web.

**Después**

- Vista de fichas en `tonematch serve`, junto al informe.
- Usar la ficha como punto de partida de `compare` y volcar a la ficha lo
  marcado como "Aplicado" (F0013, reservado).
- Validar rangos reales de cada parámetro con el catálogo, cuando F0002 esté
  completo. Hasta entonces solo se validan nombres de bloque conocidos.
- Exportar la ficha a Markdown o PDF para imprimir.

## Capabilities

### New Capabilities

- `song-sheets`: formato de la ficha de canción y comandos para crearla,
  listarla, mostrarla y validarla.
- `song-sheet-checks`: avisos de armado (L-01 a L-06) sobre la cadena y el ampli.

### Modified Capabilities

Ninguna.

## Impact

- **Código nuevo:** `src/tonematch/songs/`, `examples/songs/`, `tests/songs/`.
- **Código modificado:** `cli.py` (grupo `song`) y `service.py`.
- **Documentación:** `README.md` y `docs/architecture.md`.
- **Dependencias:** ninguna nueva. No cambia el informe JSON ni toca
  `analysis/` o `recommend/`.
