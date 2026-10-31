# CLAUDE.md

Guía para asistentes de IA (y personas) que trabajan en este repositorio.

## Qué es

`tonematch` compara una grabación de guitarra con la guitarra de una canción
(original o covers) y sugiere cómo ajustar la pedalera (hoy, Zoom G1X Four)
para acercarse a ese sonido. Ver `README.md` y `docs/architecture.md`.

## Comandos

```bash
pip install -e ".[dev]"     # instalar en modo desarrollo
pytest                      # tests (deben pasar antes de cada commit)
ruff check . && ruff format --check .
tonematch compare --mine mi.wav --reference ref.wav --json informe.json
```

## Reglas del proyecto

1. **Documentar antes de implementar.** Toda feature nueva empieza con
   `docs/features/FNNNN-*.md` a partir de la plantilla, y se agrega al índice
   `docs/README.md`. Los fixes no triviales usan `docs/fixes/`. Si un cambio
   contradice este archivo, se propone un ADR.
2. **Capas separadas** (ver `docs/architecture.md`): `analysis/` no conoce
   controles de amplificador; `recommend/` no lee archivos ni llama a la red;
   `cli.py` solo orquesta.
3. **Medir con DSP, no con un LLM** (ADR-0002). Si se usa un LLM, recibe el
   informe JSON y el catálogo, nunca el audio.
4. **Convención de signos:** las diferencias son `referencia − mía`.
5. **Audio con derechos de autor fuera del repo.** Los tests usan señales
   sintéticas de `tests/conftest.py`. `samples/` está en `.gitignore`.
6. **Tests en la ruta espejo:** `src/tonematch/x/y.py` → `tests/x/test_y.py`.
   Cada requisito `R-NN` de una feature tiene su test o una prueba manual
   documentada.
7. **Umbrales y constantes de la heurística** viven al inicio de
   `recommend/rules.py`. Cambiarlos exige registrar el motivo y la evidencia en
   la sección 11 de la feature correspondiente.
8. **Informe JSON versionado:** si cambia su forma, subir `REPORT_VERSION` en
   `report.py`.
9. **Pedal:** ningún código escribe al dispositivo sin respaldo previo y modo
   `--dry-run` por defecto (aplica desde F0005). No usar formatos propietarios
   de ToneLib; leer el estado del pedal por MIDI.
10. **Secretos** (claves de API) solo en variables de entorno, nunca en el
    repo.
11. **Idioma:** documentación, mensajes de la CLI y comentarios en español;
    identificadores de código en inglés.

## Al terminar una tarea

- `pytest` y `ruff` en verde.
- Actualizar la sección 14 ("real") y 17 (historial) de la feature.
- Si cambió algo de arquitectura, actualizar `docs/architecture.md`.
