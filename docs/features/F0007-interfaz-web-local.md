# F0007 — Interfaz web local: subir archivos, ver el informe e iterar

| campo | valor |
|---|---|
| **Estado** | `implementada` (v0.2.0) |
| **Tipo** | feature |
| **Autor** | p.bastian.2021@gmail.com |
| **Revisor** | auto-revisión |
| **Creado** | 2026-10-30 |
| **Última actualización** | 2026-10-30 |
| **Versión del documento** | 1.0 |
| **Módulo** | CLI · web · transversal |
| **Cambio OpenSpec** | N/A |
| **Issue** | — |
| **Rama / PR** | — |
| **Relacionado** | F0001 (análisis que se muestra), diseño "tonematch — vistas" (canvas de Claude Design), `docs/architecture.md` |

## 0. Resumen

`tonematch serve` abre en el navegador una página local donde eliges tu
grabación y las referencias desde tu PC, pulsas "Comparar" y ves qué perillas
mover, gráficos de las diferencias y cómo vas mejorando toma a toma. Nada sale
de tu computadora.

## 1. Contexto y problema

- **Problema:** la CLI de F0001 funciona, pero escribir rutas y leer tablas en
  Markdown es incómodo para el ciclo grabar → comparar → ajustar.
- **Estado actual:** solo `tonematch compare` por consola.
- **Evidencia:** pedido del usuario; diseño de cuatro vistas aprobado en el
  canvas "tonematch — vistas".

## 2. Objetivo y métricas de éxito

Al terminar, el músico puede comparar archivos desde el navegador sin usar la
terminal (salvo para arrancar `tonematch serve`) y ver el informe y su
evolución, sin conexión a internet.

| métrica | valor actual | objetivo | cómo se mide |
|---|---|---|---|
| Clics desde abrir la página hasta ver el informe | — | ≤ 3 (elegir, elegir, comparar) | prueba manual |
| Dependencias nuevas | — | 0 | `pyproject.toml` |
| Funciona a 390 px de ancho sin scroll horizontal | — | sí | prueba en navegador (ver §15) |

## 3. Usuarios

| usuario | qué necesita | qué cambia para él |
|---|---|---|
| Músico | comparar sin escribir comandos ni rutas | elige archivos con el selector o arrastrándolos |
| Contribuidor | tocar la UI sin toolchain de frontend | HTML, CSS y JS planos, sin build |

## 4. Alcance

### 4.1 Incluido

- Comando `tonematch serve [--port] [--no-browser]`, solo en `127.0.0.1`.
- Vista **Subir**: selector y arrastrar-soltar, una grabación propia y una o
  más referencias, fragmento opcional por lado, botón deshabilitado hasta que
  falte nada, progreso y errores.
- Vista **Informe**: KPIs, sugerencias ordenadas con "Aplicado", diferencia
  por banda (gráfico divergente con zona de umbral), perfil de frecuencias,
  medidores de saturación/brillo/dinámica, descarga del JSON, estado "sin
  cambios".
- Vista **Iteraciones**: diferencia media por toma con objetivo (mitad de la
  primera), sugerencias de cada toma y tabla de bandas por toma. Historial en
  el navegador, agrupado por conjunto de referencias.
- `service.py`: caso de uso común a CLI y web.

### 4.2 Fuera de alcance

- Grabar desde el navegador (micrófono / interfaz): sigue siendo con archivos
  (ADR-0001).
- Separar la guitarra de la mezcla (F0003).
- Cuentas, servidor público o acceso desde otra máquina de la red.
- Guardar el historial en el servidor o sincronizarlo entre dispositivos.

### 4.3 Después (backlog)

- Reproducir los dos audios en la página (A/B) con forma de onda y selección
  del fragmento arrastrando.
- Nombres de parámetros del G1X Four en las sugerencias (F0002).
- Exportar el historial.

## 5. Requisitos

| ID | requisito | tipo | prioridad |
|---|---|---|---|
| R-01 | `tonematch serve` DEBE servir la interfaz en `http://127.0.0.1:<puerto>/` y abrir el navegador salvo `--no-browser`. | funcional | Must |
| R-02 | El usuario DEBE poder elegir su grabación (1) y referencias (≥ 1) desde su PC, por selector o arrastrando. | funcional | Must |
| R-03 | "Comparar" DEBE estar deshabilitado y explicar qué falta mientras falten archivos. | funcional | Must |
| R-04 | `POST /api/compare` DEBE devolver el informe JSON (v0.2) o un 400 con `detail` legible que nombre el archivo afectado. | funcional | Must |
| R-05 | El informe DEBE mostrar sugerencias ordenadas, diferencia por banda con umbral, perfil por banda y medidores de saturación, brillo y dinámica. | funcional | Must |
| R-06 | Sin sugerencias, DEBE mostrarse el estado "tu tono ya se parece". | funcional | Must |
| R-07 | Cada comparación DEBE guardarse como toma en el navegador; la vista Iteraciones muestra las tomas con las mismas referencias. | funcional | Should |
| R-08 | El usuario DEBE poder descargar el informe JSON. | funcional | Should |
| R-09 | El servidor NO DEBE escuchar fuera de `127.0.0.1` ni guardar los audios tras responder. | no funcional | Must |
| R-10 | Solo se admiten WAV/FLAC/OGG/MP3 y hasta 200 MB por comparación. | no funcional | Must |
| R-11 | Sin dependencias nuevas de Python ni build de frontend. | no funcional | Should |
| R-12 | Usable a 390 px de ancho, controles de ≥ 44 px, contraste AA. | no funcional | Should |

## 6. Escenarios y criterios de aceptación

```
R-03 · Escenario: falta la referencia
  DADO  que elegí solo mi grabación
  CUANDO miro la barra de acción
  ENTONCES "Comparar" está deshabilitado y dice "Falta al menos una referencia"

R-04 · Escenario: comparación correcta con dos referencias
  DADO  mi grabación y dos referencias válidas
  CUANDO pulso Comparar
  ENTONCES recibo 200, report_version "0.2", sources con los nombres originales
           y se abre la vista Informe

R-04 · Escenario: grabación en silencio
  DADO  una grabación de ceros
  CUANDO comparo
  ENTONCES recibo 400 con detail que empieza por "mia.wav:" y menciona silencio,
           y la vista Subir muestra el error

R-04 · Escenario: formato no admitido
  DADO  un archivo .txt como grabación
  CUANDO comparo
  ENTONCES recibo 400 con "formato no admitido"

R-04 · Escenario: fragmento invertido
  DADO  inicio 5 y fin 2
  CUANDO comparo
  ENTONCES recibo 400 "El fin del fragmento debe ser mayor que el inicio."

R-06 · Escenario: tonos parecidos
  DADO  un informe sin sugerencias
  CUANDO se muestra
  ENTONCES aparece "Tu tono ya se parece a la referencia" en lugar de la lista

R-07 · Escenario: segunda toma
  DADO  una comparación previa con las mismas referencias
  CUANDO comparo una nueva toma
  ENTONCES Iteraciones muestra 2 barras, la línea objetivo y la tabla con 2 columnas

R-09 · Escenario: ruta fuera de la interfaz
  DADO  el servidor en marcha
  CUANDO pido /../pyproject.toml
  ENTONCES recibo 404
```

## 7. Diseño de la solución

```
navegador (index.html + app.js)
   │  FormData: mine, reference×N, start, end, ref_start, ref_end
   ▼
web/server.py  POST /api/compare
   ├─ parse_multipart()        (email.parser, stdlib)
   ├─ archivos → carpeta temporal (se borra al responder)
   ├─ service.run_comparison()  ← mismo caso de uso que la CLI
   └─ report.to_dict()          → JSON v0.2
   ▼
app.js: renderReport() / saveTake() → localStorage → renderIterations()
```

- Las vistas son secciones de una sola página, navegadas por `#subir`,
  `#informe`, `#iteraciones`.
- Los gráficos son `div` con CSS (sin librería), siguiendo el canvas.
- El historial vive en `localStorage` (`tonematch.history.v1`), agrupado por
  la lista ordenada de nombres de referencia.
- No hay trabajo asíncrono: una petición por comparación (≈ 1 s para 30 s de
  audio). El progreso por pasos es orientativo.

## 8. Contratos y datos

### 8.1 Interfaz

| método y ruta | petición | respuesta | errores (`detail`) | consumidor |
|---|---|---|---|---|
| `GET /` · `/app.js` · `/app.css` | — | estáticos | 404 "No encontrado." | navegador |
| `GET /api/health` | — | `{"status":"ok","version"}` | — | diagnóstico |
| `POST /api/compare` | multipart: `mine` (1 archivo), `reference` (≥ 1), `start`, `end`, `ref_start`, `ref_end` (opcionales, segundos; admite coma) | informe JSON v0.2 | 400: "Falta tu grabación.", "Falta al menos una referencia.", "<archivo>: formato no admitido…", "<archivo>: …silencio…", "El fin del fragmento…"; 413: "…200 MB…"; 500: "Error inesperado…" | `app.js` |
| `tonematch serve [--port N] [--no-browser]` | — | servidor en primer plano | código 2 si el puerto está ocupado | músico |

### 8.2 Formatos de datos

| estructura | cambio | versión | compatibilidad |
|---|---|---|---|
| Informe JSON | se agrega `summary` (`mean_abs_db`, `band_threshold_db`, `suggestion_count`, `first_control`) | 0.1 → 0.2 | solo agrega campos; los lectores de 0.1 siguen funcionando |
| Textos de `reason` | coma decimal y nombre legible de la banda | — | cambia el texto, no la forma |
| Historial del navegador | nuevo: `refKey`, `references`, `mine`, `at`, `mean_abs_db`, `band_db`, `threshold`, `suggestions` | `tonematch.history.v1` | — |

### 8.3 Entradas y salidas

| entrada o salida | ubicación | formato | volumen |
|---|---|---|---|
| Audios subidos | carpeta temporal del sistema, se borra al responder | WAV/FLAC/OGG/MP3 | ≤ 200 MB por petición |
| Informe | respuesta HTTP; descarga opcional | JSON | < 10 KB |
| Historial | `localStorage` del navegador | JSON | ≤ 200 tomas |

## 9. Interfaz y experiencia de uso

- **Diseño de referencia:** canvas "tonematch — vistas" (Subir, Informe,
  Iteraciones, Estados). Azul = tu grabación, ámbar = referencia; los
  marcadores también difieren en forma (círculo / cuadrado).
- **Estados:** sin archivos (botón deshabilitado + qué falta) · procesando
  (pasos + barra) · error (tarjeta con el `detail` y qué revisar) · éxito ·
  sin cambios · informe vacío · iteraciones vacías.
- **Mensajes:** sin conexión con el servidor → "¿Sigue abierta la terminal
  con `tonematch serve`?".
- **Accesibilidad:** inputs reales con `label`, botones reales, `aria-label`
  en gráficos con los valores, foco visible, objetivos ≥ 44 px.

## 10. Decisiones

| # | decisión | alternativa descartada | por qué | quién / cuándo |
|---|---|---|---|---|
| 1 | Servidor con `http.server` de la stdlib | FastAPI / Flask | cero dependencias nuevas; suficiente para un usuario local | autor, 2026-10-30 |
| 2 | HTML/CSS/JS planos, sin framework ni build | React + Vite | 3 archivos, sin toolchain; fácil de modificar | autor, 2026-10-30 |
| 3 | Historial en `localStorage` | archivo en el servidor | no hay estado en el servidor; privado por navegador | autor, 2026-10-30 |
| 4 | Solo `127.0.0.1` | escuchar en la red local | herramienta personal; evita exponer un endpoint de subida | autor, 2026-10-30 |
| 5 | Caso de uso en `service.py`, compartido con la CLI | duplicar la orquestación | una sola fuente de verdad | autor, 2026-10-30 |
| 6 | Gráficos con `div` | librería de gráficos | coincide con el canvas y no requiere red | autor, 2026-10-30 |

## 11. IA / ML y heurísticas de audio

N/A: muestra lo que calcula F0001. Las escalas de los medidores (saturación
3·10⁻⁴…0,3 log, brillo 200 Hz…4 kHz log, cresta 3…20 dB) son orientativas y se
recalibrarán junto con F0001 §11.

## 12. Seguridad, derechos y equipo

- El servidor escucha solo en `127.0.0.1`; los audios se escriben en una
  carpeta temporal con nombres saneados y se borran al terminar.
- Rutas estáticas por lista blanca (`STATIC_FILES`): no hay acceso al disco
  por URL.
- Límite de 200 MB por petición; extensiones permitidas por lista blanca.
- La única petición externa es la hoja de Google Fonts (opcional; sin red se
  usan las fuentes del sistema). Ningún audio ni informe sale del equipo.
- Los nombres de archivo se insertan con `textContent`, nunca como HTML.

## 13. Riesgos, dependencias y preguntas abiertas

| riesgo | impacto | mitigación |
|---|---|---|
| Archivos grandes (canción completa en WAV) tardan en subir y analizarse | medio | recomendar recortar; límite de 200 MB |
| MP3 depende de la versión de libsndfile instalada | medio | mensaje claro; recomendar WAV/FLAC |
| El historial se pierde al borrar datos del navegador | bajo | botón de descarga del JSON |
| Puerto 8765 ocupado | bajo | `--port` y mensaje con sugerencia |

**Preguntas abiertas:**

1. ¿Agregar reproducción A/B y selección del fragmento sobre la forma de onda?
   — autor (backlog).

## 14. Plan de implementación

| # | tarea | requisito(s) | estimación | real |
|---|---|---|---|---|
| 1 | Diseño de vistas en Claude Design | R-05, R-06, R-07 | 0,5 d | 0,5 d |
| 2 | `service.py` y CLI sobre él | — | 0,25 d | 0,25 d |
| 3 | Informe v0.2 (`summary`) | R-04 | 0,25 d | 0,25 d |
| 4 | Servidor y API | R-01, R-04, R-09, R-10 | 0,5 d | 0,5 d |
| 5 | Interfaz: Subir | R-02, R-03 | 0,5 d | 0,5 d |
| 6 | Interfaz: Informe | R-05, R-06, R-08 | 0,5 d | 0,5 d |
| 7 | Interfaz: Iteraciones | R-07 | 0,5 d | 0,5 d |
| 8 | Tests y prueba en navegador (escritorio y móvil) | todos | 0,5 d | 0,5 d |

## 15. Tests

| escenario | test | tipo | archivo |
|---|---|---|---|
| R-01 estáticos | `test_index_and_assets_are_served` | integración | `tests/web/test_server.py` |
| R-09 ruta externa | `test_unknown_path_is_404` | integración | `tests/web/test_server.py` |
| R-04 éxito | `test_compare_returns_report_with_summary` | integración | `tests/web/test_server.py` |
| R-04 sin referencia | `test_missing_reference_is_400` | integración | `tests/web/test_server.py` |
| R-04 silencio | `test_silence_reports_file_name_without_internal_prefix` | integración | `tests/web/test_server.py` |
| R-04 formato | `test_unsupported_format_is_400` | integración | `tests/web/test_server.py` |
| R-04 fragmento | `test_inverted_segment_is_400` | integración | `tests/web/test_server.py` |
| Caso de uso | `test_run_comparison_*` | unitario | `tests/test_service.py` |
| R-02, R-03, R-05, R-07, R-12 | flujo completo en Chrome headless a 1280 y 390 px (2 tomas, error, sin scroll horizontal) | manual | — (2026-10-30, OK) |

## 16. Resultado

- **Qué se entregó:** una página local que se abre con `tonematch serve`, donde
  eliges tus archivos, ves qué cambiar con gráficos claros y sigues tu
  progreso entre tomas. No requiere instalar nada más.
- **Diferencias con el plan:** los motivos de las sugerencias pasaron a usar
  coma decimal y nombres de banda legibles (antes `'presence'`), detectado en
  la prueba en navegador.
- **Deuda técnica:** sin tests automáticos del JS (no hay framework de tests
  de frontend); se cubre con la prueba manual documentada.
- **Docs actualizados:** `README.md`, `CLAUDE.md`, `docs/README.md`,
  `docs/architecture.md`, F0001 (historial).

## 17. Historial

| fecha | versión | autor | cambio |
|---|---|---|---|
| 2026-10-30 | 0.1 | p.bastian.2021@gmail.com | creado a partir del diseño de vistas |
| 2026-10-30 | 1.0 | p.bastian.2021@gmail.com | implementado; 24 tests y prueba en navegador |
| 2026-10-31 | 1.1 | p.bastian.2021@gmail.com | F0009: curva de diferencia, efectos, avisos, confianza, calibración y aprendizaje desde "Aplicado" |
