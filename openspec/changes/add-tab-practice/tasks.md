# Tasks

## 1. Formato y validador

- [ ] 1.1 Crear `tabs/schema.py` con los errores por ruta de campo (R-01, R-02); verificar con `pytest tests/tabs/test_schema.py`
- [ ] 1.2 Agregar `tonematch tab validate` vía `service.py` (R-02); verificar los códigos de salida en `tests/test_cli.py`
- [ ] 1.3 Crear dos tabs inventadas, los casos de `examples/tabs/invalid/` y la guía de transcripción (R-15); verificar con `test_examples_validate` y `test_invalid_examples_report_expected_errors`

## 2. Vista y dibujo

- [ ] 2.1 Servir `practice.js` desde la lista blanca y agregar la pestaña Practicar; verificar con `test_practice_asset_is_served`
- [ ] 2.2 Cargar y validar la tab en el navegador, con sus errores (R-03, R-13); verificar en la pestaña de red que no se envía y que un título con HTML se ve como texto
- [ ] 2.3 Dibujar secciones, notas, técnicas y conteo en SVG (R-04, R-06); verificar las dos tabs de ejemplo a 1280 y 390 px
- [ ] 2.4 Agregar el selector de pista (R-11); verificar con la tab de ejemplo de dos pistas

## 3. Reproducción y controles

- [ ] 3.1 Programar click y tonos con el reloj de Web Audio y mover el cursor (R-05); verificar el escenario del compás 2/4 a otro tempo
- [ ] 3.2 Agregar el tempo y los sonidos por separado (R-09, R-10); verificar los límites 40 y 200 y la cuenta de entrada con el click apagado
- [ ] 3.3 Agregar repetición, navegación, clic y atajos (R-07, R-08, R-12); verificar cada escenario de `specs/tab-practice/spec.md` a mano
- [ ] 3.4 Actualizar la regla 2 de `CLAUDE.md` y `docs/architecture.md`; verificar que describen la vista nueva

## 4. Integración

- [ ] 4.1 Recorrer el flujo completo a 1280 y 390 px, con controles de 44 px y contraste AA (R-14), y anotar el resultado en F0012
- [ ] 4.2 Comprobar que `pyproject.toml` no suma dependencias y que `pytest` y `ruff` pasan

## Workflow follow-up

- Archivar con `openspec archive add-tab-practice` y completar las secciones 16 y 17 de F0012.
