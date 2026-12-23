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
npx @fission-ai/openspec@2.4.2 validate --all --strict  # specs (Node 22.20 o superior)
tonematch compare --mine mi.wav --reference ref.wav --json informe.json
tonematch serve             # interfaz web local en http://127.0.0.1:8765
tonematch catalog "NYC Muff"  # parámetros y rangos de un efecto del pedal
tonematch evaluate          # evaluación con respuesta conocida (debe dar todos los casos correctos)
pytest -m "not slow"        # tests rápidos, sin la evaluación completa
```

## Flujo de cada feature

Seguir siempre [`docs/workflow.md`](docs/workflow.md) (ADR-0004), en este orden:

1. **Abrir el issue y proponer:** issue en GitHub, rama
   `feat/FNNNN-nombre-corto`, cambio de OpenSpec en `openspec/changes/<nombre>/`
   y su ficha en `docs/features/`.
2. **Diseñar las vistas**, si las hay, con el
   [design system de ToneMatch](https://claude.ai/artifact/VDBscmUhAPWeb3vp9DUFCn).
3. **Implementar** en la capa que corresponde, con tests y documentación en inglés.
4. **Verificar:** `ruff`, `pytest`, `tonematch evaluate` y `openspec validate`.
5. **Abrir la PR como borrador** con la plantilla completa y un título como
   `feat(F0011): add song sheets`.
6. **Revisar** con `/code-review high <número de PR>`, resolver los hallazgos y
   anotar el resultado en la PR.
7. **Cerrar:** archivar el cambio y marcar la PR como lista. La fusiona el dueño
   del repositorio.

## Reglas del proyecto

1. **Documentar antes de implementar.** Toda feature nueva empieza con un
   cambio de OpenSpec y su ficha `docs/features/FNNNN-*.md`, que se agrega al
   índice `docs/README.md`. Los fixes no triviales usan `docs/fixes/`. Si un
   cambio contradice este archivo, se propone un ADR.
2. **Capas separadas** (ver `docs/architecture.md`): `analysis/` no conoce
   controles de amplificador; `recommend/` no lee archivos ni llama a la red;
   `cli.py` y `web/server.py` solo orquestan, ambos a través de `service.py`.
   La interfaz web (`web/static/`) no calcula medidas: solo muestra el informe.
   `tests/test_architecture.py` comprueba las importaciones entre capas; una
   carpeta nueva se declara ahí.
3. **Medir con DSP, no con un LLM** (ADR-0002). La calibración guarda solo
   números (`~/.tonematch/calibration.json`), nunca audio. Si se usa un LLM, recibe el
   informe JSON y el catálogo, nunca el audio.
4. **Convención de signos:** las diferencias son `referencia − mía`.
5. **Audio con derechos de autor fuera del repo.** Los tests usan señales
   sintéticas de `tests/conftest.py`. `samples/` está en `.gitignore`.
6. **Tests en la ruta espejo:** `src/tonematch/x/y.py` → `tests/x/test_y.py`.
   Cada requisito `R-NN` de una feature tiene su test o una prueba manual
   documentada.
7. **Evaluación antes que intuición** (ADR-0003). Cualquier cambio en
   `analysis/` o `recommend/` se valida con `tonematch evaluate`: no puede
   bajar el número de casos correctos ni agregar falsos positivos. Las
   constantes viven al inicio de cada módulo; si cambian, se registra el
   resultado en la sección 11 de F0009. Un caso que no se puede resolver sin
   falsos positivos se marca como `known_limit`, no se fuerza con umbrales.
8. **Informe JSON versionado y estricto:** si cambia su forma, subir
   `REPORT_VERSION` en `report.py`. Nada de NaN/Infinity (el navegador no los
   acepta): `report._finite` los convierte en null.
9. **Pedal:** ningún código escribe al dispositivo sin respaldo previo y modo
   `--dry-run` por defecto (aplica desde F0005). No usar formatos propietarios
   de ToneLib; leer el estado del pedal por MIDI.
10. **Secretos** (claves de API) solo en variables de entorno, nunca en el
    repo.
11. **Web local:** el servidor escucha solo en `127.0.0.1`, no guarda audios
    y sirve estáticos por lista blanca. Sin dependencias nuevas ni build de
    frontend salvo ADR. Nombres de archivo en la UI siempre con
    `textContent`.
12. **Idioma:** documentación, docstrings y comentarios nuevos en inglés, igual
    que los identificadores. Lo que ve el usuario (CLI, informe y web) va en
    español. Lo ya escrito en español no se traduce de paso en otra PR.

## Al terminar una tarea

- `pytest` y `ruff` en verde.
- En cada pull request, `.github/workflows/ci.yml` ejecuta `pytest`, `ruff`,
  `tonematch evaluate` y `openspec validate`, y `pr-rules.yml` comprueba la
  rama, el título, el issue, la especificación, el design system y la revisión. Si cambia un comando de este
  archivo, cambiarlo también ahí.
- Si tocaste `web/static/`, probar el flujo en el navegador a 1280 px y a
  390 px de ancho.
- Marcar las tareas de `tasks.md` y actualizar el resultado y el historial de la
  ficha de la feature.
- Anotar en `CHANGELOG.md` lo que el usuario puede notar.
- Si cambió algo de arquitectura, actualizar `docs/architecture.md`.
