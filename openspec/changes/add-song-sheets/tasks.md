# Tasks

## 1. Formato y validación de forma

- [ ] 1.1 Crear `songs/model.py` con las dataclasses y los errores con ruta de campo (R-01, R-05, R-07); verificar con `pytest tests/songs/test_model.py`
- [ ] 1.2 Validar la afinación con equivalencia de sostenidos y bemoles (R-08); verificar con `test_flats_and_sharps_are_equivalent`
- [ ] 1.3 Rechazar campos desconocidos en todos los niveles (R-09); verificar con `test_unknown_field_is_error`

## 2. Archivos y comandos

- [ ] 2.1 Crear `songs/io.py` y `songs/template.json`, con la carpeta configurable (R-02, R-10); verificar con `pytest tests/songs/test_io.py`
- [ ] 2.2 Crear `songs/render.py` (R-04); verificar con `test_show_renders_each_patch_in_chain_order`
- [ ] 2.3 Agregar `song new`, `list`, `show` y `validate` vía `service.py` (R-02 a R-05); verificar los códigos de salida con `test_song_commands_exit_codes`
- [ ] 2.4 Documentar los comandos en `README.md` y el módulo en `docs/architecture.md`; verificar que cada comando del README se ejecuta tal como está escrito

## 3. Reglas de armado

- [ ] 3.1 Crear `songs/blocks.py` con los bloques de R0002 y su rol (R-06); verificar con un test que cubre los 16 bloques de la tabla y el bloque desconocido
- [ ] 3.2 Crear `songs/lint.py` con L-01 a L-05 (R-06); verificar un test que dispara y uno que no por cada regla en `tests/songs/test_lint.py`
- [ ] 3.3 Agregar `lint_ignore` con motivo obligatorio (R-12); verificar con `test_lint_ignore_requires_reason`
- [ ] 3.4 Agregar la sugerencia de delay L-06 (R-13); verificar con un test a 120 BPM (500 y 250 ms)

## 4. Fichas de ejemplo e integración

- [ ] 4.1 Escribir las seis fichas de R0002 en `examples/songs/`; verificar con `test_examples_validate` que pasan sin errores ni avisos sin justificar
- [ ] 4.2 Crear una ficha de una canción nueva desde la plantilla; verificar que toma 15 minutos o menos y anotar el tiempo en F0011
- [ ] 4.3 Comprobar que `pyproject.toml` no suma dependencias (R-11) y que `pytest` y `ruff` pasan

## Workflow follow-up

- Archivar con `openspec archive add-song-sheets` y completar las secciones 16 y 17 de F0011.
