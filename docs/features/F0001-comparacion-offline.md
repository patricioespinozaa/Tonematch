# F0001 — Comparación offline de tono con sugerencias de ajuste

| campo | valor |
|---|---|
| **Estado** | `implementada`; heurística de §11 reemplazada por F0009 (v0.3) |
| **Tipo** | feature |
| **Autor** | p.bastian.2021@gmail.com |
| **Revisor** | auto-revisión |
| **Creado** | 2026-10-30 |
| **Última actualización** | 2026-10-30 |
| **Versión del documento** | 0.1 |
| **Módulo** | audio · análisis · recomendaciones · CLI |
| **Cambio OpenSpec** | N/A (primer cambio, previo a adoptar OpenSpec) |
| **Issue** | — |
| **Rama / PR** | — |
| **Relacionado** | ADR-0001, ADR-0002, `docs/architecture.md`, F0002 (catálogo), F0003 (separación) |

## 0. Resumen

Grabo mi guitarra tocando un fragmento de una canción, le paso ese audio y el
de la guitarra original (o de covers) a `tonematch`, y me dice qué perillas
mover y en qué orden (Gain, Bass, Middle, Treble, Presence, compresor) para
acercarme a ese sonido. Repito grabar → comparar → ajustar hasta que suene
parecido.

## 1. Contexto y problema

- **Problema:** hoy pido a Claude una configuración "de memoria" para cada
  canción. No hay forma de verificar si mi sonido se parece al original ni de
  saber qué cambiar después.
- **Estado actual:** ajuste manual en ToneLib-Zoom guiado por texto.
- **Evidencia:** conversación inicial del proyecto; la comparación en vivo se
  descartó por complejidad (ADR-0001).

## 2. Objetivo y métricas de éxito

Al terminar, el músico puede comparar un archivo propio con una o más
referencias y obtener una lista ordenada de ajustes, sin conexión a internet,
en menos de 10 s por fragmento de 30 s.

| métrica | valor actual | objetivo | cómo se mide |
|---|---|---|---|
| Distancia espectral media (|dB| promedio de bandas) tras 3 iteraciones | sin medir | reducir ≥ 50 % respecto a la inicial | `band_db` del informe JSON en cada iteración |
| Tiempo de análisis (30 s de audio) | < 1 s con audio sintético | < 10 s | cronometrar `tonematch compare` |
| Sugerencias que el usuario considera acertadas | sin medir | ≥ 70 % | registro manual en la sección 11 |

## 3. Usuarios

| usuario | qué necesita | qué cambia para él |
|---|---|---|
| Músico con G1X Four | saber qué perilla mover para sonar como una canción | recibe una lista priorizada en lugar de adivinar |
| Contribuidor | entender y ajustar la heurística | reglas en un solo archivo, con tests |
| Sistema / LLM (futuro, F0004) | datos numéricos estables | informe JSON versionado |

Depende de cómo graba el usuario: idealmente por línea (salida del pedal a una
interfaz), no por micrófono del celular frente al parlante.

## 4. Alcance

### 4.1 Incluido

- Carga de WAV/FLAC/OGG (y MP3 si libsndfile lo soporta), mono, remuestreo a
  44,1 kHz, recorte por segundos.
- Perfil tonal: 5 bandas, centroide, planitud espectral, factor de cresta.
- Comparación contra una o varias referencias promediadas.
- Sugerencias sobre controles genéricos con prioridad.
- Informe en Markdown (consola) y JSON.

### 4.2 Fuera de alcance

- Aislar la guitarra de una mezcla completa: el usuario entrega la referencia
  ya aislada (Moises, Demucs a mano). Se automatiza en F0003.
- Nombres de parámetros concretos del G1X Four: F0002.
- Escribir al pedal: F0005.
- Análisis en vivo o en tiempo real.
- Alinear automáticamente los fragmentos: se usa `--start/--end`.

### 4.3 Después (backlog)

- Detección de reverb y delay (cola de decaimiento): requiere fragmentos con
  silencios; difícil con pistas separadas.
- Detección de modulación (chorus, flanger, phaser).
- Explicación y valores concretos con un LLM: F0004.

## 5. Requisitos

| ID | requisito | tipo | prioridad |
|---|---|---|---|
| R-01 | El sistema DEBE cargar un archivo de audio y convertirlo a mono a 44,1 kHz. | funcional | Must |
| R-02 | El sistema DEBE rechazar con un mensaje claro archivos inexistentes, silencio o fragmentos de menos de 0,5 s. | funcional | Must |
| R-03 | El perfil tonal NO DEBE depender del volumen de la grabación. | funcional | Must |
| R-04 | El sistema DEBE calcular la diferencia por banda como `referencia − mía` en dB. | funcional | Must |
| R-05 | El sistema DEBE promediar varias referencias en un único objetivo. | funcional | Should |
| R-06 | El sistema DEBE sugerir ajustes ordenados por prioridad, con el Gain primero cuando difiere la saturación. | funcional | Must |
| R-07 | El sistema NO DEBE sugerir cambios cuando todas las diferencias están bajo el umbral. | funcional | Must |
| R-08 | El sistema DEBE poder guardar el informe en JSON con `report_version`. | funcional | Must |
| R-09 | El análisis DEBE funcionar sin conexión a internet. | no funcional | Must |
| R-10 | Un fragmento de 30 s DEBE analizarse en menos de 10 s en un portátil común. | no funcional | Should |

## 6. Escenarios y criterios de aceptación

```
R-02 · Escenario: archivo inexistente
  DADO  una ruta que no existe
  CUANDO ejecuto tonematch compare --mine nope.wav --reference x.wav
  ENTONCES veo "Error: No existe el archivo: nope.wav" y el código de salida es 2

R-02 · Escenario: silencio
  DADO  un audio de 2 s de ceros
  CUANDO se analiza
  ENTONCES se lanza AnalysisError

R-03 · Escenario: mismo audio a distinto volumen
  DADO  una señal y la misma señal a 0,1x
  CUANDO se analizan ambas
  ENTONCES los niveles por banda difieren menos de 0,01 dB

R-04 · Escenario: referencia más brillante
  DADO  mi grabación oscura y una referencia brillante
  CUANDO las comparo
  ENTONCES band_db["high_mid"] > 0 y centroid_ratio > 1

R-06 · Escenario: falta de medios
  DADO  una diferencia de +4,5 dB en "mid" y nada más
  CUANDO pido sugerencias
  ENTONCES recibo una sola: subir Middle ~30 puntos

R-06 · Escenario: saturación distinta y EQ distinta
  DADO  planitud x0,5 y +15 dB en "high_mid"
  CUANDO pido sugerencias
  ENTONCES la primera es bajar Gain y la segunda subir Treble

R-07 · Escenario: tonos ya parecidos
  DADO  diferencias de banda menores a 2 dB y planitud/cresta similares
  CUANDO pido sugerencias
  ENTONCES la lista está vacía y el informe lo dice
```

## 7. Diseño de la solución

```
tonematch compare --mine mi.wav --reference ref1.wav [ref2.wav…]
   │
   ├─ audio/io.py        load_audio()        → mono, 44,1 kHz, recorte
   ├─ analysis/features  analyze()           → ToneProfile (por archivo)
   ├─ analysis/compare   average_profiles()  → objetivo único
   │                     compare()           → ToneDiff (referencia − mía)
   ├─ recommend/engine   recommend()         → [Suggestion] ordenadas (F0009)
   └─ report.py          to_markdown / to_json
```

- Ventanas de 4096 muestras (≈ 93 ms) con salto de 1024; se ignoran las
  tramas 45 dB por debajo de la más fuerte para que los silencios no sesguen
  el espectro.
- Niveles por banda relativos a la energía total entre 80 Hz y 10 kHz: así el
  volumen de la grabación no influye (R-03).
- No hay trabajo pesado: todo es NumPy en memoria.

## 8. Contratos y datos

### 8.1 Interfaz

| comando o función | entrada | salida | errores | consumidor |
|---|---|---|---|---|
| `tonematch analyze FILE [--start] [--end]` | ruta | ToneProfile en JSON por consola | código 2 + mensaje | músico |
| `tonematch compare --mine F --reference F… [--start --end --ref-start --ref-end --json OUT]` | rutas | informe Markdown; JSON opcional | código 2 + mensaje | músico, F0004 |
| `analyze(samples, sr)` | ndarray mono | `ToneProfile` | `AnalysisError` | código |
| `compare(mine, ref)` | 2 × `ToneProfile` | `ToneDiff` | — | código |
| `suggest(diff)` | `ToneDiff` | `list[Suggestion]` | — | código |

### 8.2 Formatos de datos

| estructura | cambio | versión | compatibilidad |
|---|---|---|---|
| Informe JSON (`sources`, `mine`, `reference`, `diff`, `suggestions`) | nuevo | `report_version: "0.1"` | — |

### 8.3 Entradas y salidas

| entrada o salida | ubicación | formato | volumen |
|---|---|---|---|
| Mi grabación | archivo local (`samples/`, ignorado por git) | WAV/FLAC/OGG/MP3 | 10–60 s típico |
| Referencias | archivo local | ídem, guitarra aislada | 1–5 archivos |
| Informe | consola / archivo `.json` | Markdown / JSON | < 10 KB |

## 9. Interfaz y experiencia de uso

- Salida en consola, en español, con tabla de diferencias y lista numerada de
  cambios. Cada sugerencia incluye control, dirección, puntos aproximados y
  motivo.
- Cierra siempre con el recordatorio de aplicar uno o dos cambios y volver a
  comparar.
- Errores: una línea `Error: …` en stderr y código de salida 2.

## 10. Decisiones

| # | decisión | alternativa descartada | por qué | quién / cuándo |
|---|---|---|---|---|
| 1 | Comparar archivos, no audio en vivo | captura en tiempo real | mucho más simple y suficiente para el ciclo grabar-ajustar (ADR-0001) | autor, 2026-10-30 |
| 2 | Heurística de reglas explicable | modelo entrenado / LLM directo | no hay datos para entrenar; las reglas se pueden testear y calibrar (ADR-0002) | autor, 2026-10-30 |
| 3 | Controles genéricos (Bass, Middle…) en vez de parámetros del G1X Four | mapear directo al pedal | desacopla el análisis del equipo; el mapeo llega con F0002 | autor, 2026-10-30 |
| 4 | Gain siempre primero | ordenar solo por tamaño de la diferencia | la distorsión cambia todo el espectro; ecualizar antes es trabajo perdido | autor, 2026-10-30 |
| 5 | `soundfile` con respaldo a `scipy` para WAV | solo librosa | menos dependencias; librosa se podrá sumar si hace falta | autor, 2026-10-30 |

## 11. IA / ML y heurísticas de audio

- **Componente:** reglas en `recommend/rules.py` (eliminado el 2026-12-23; lo
  reemplaza `recommend/engine.py`, F0009).
- **Versión:** constantes al inicio del archivo (`BAND_THRESHOLD_DB = 2.0`,
  `DB_PER_KNOB_STEP = 1.5`, `CREST_THRESHOLD_DB = 2.0`, `FLATNESS_UP = 1.3`).
  Cualquier cambio se registra en el historial de este documento.
- **Evaluación:** pendiente. Plan: 5 canciones, para cada una grabar el
  fragmento, aplicar las sugerencias durante 3 iteraciones y registrar
  `band_db` en cada una (tabla abajo).
- **Costo:** solo CPU local, sin llamadas externas.
- **Reproducibilidad:** los tests sintéticos fijan el comportamiento; la
  evaluación real se registra aquí con fecha, guitarra y patch.

| canción | guitarra / pastilla | iteración | |dB| medio | ¿suena más parecido? |
|---|---|---|---|---|
| — | — | — | — | — |

## 12. Seguridad, derechos y equipo

- Las pistas de referencia son audio con derechos: viven en `samples/`
  (ignorado por git) y no se suben a ningún servicio.
- No hay red, secretos ni escritura al pedal en esta feature.
- Tests 100 % con señales sintéticas (`tests/conftest.py`).

## 13. Riesgos, dependencias y preguntas abiertas

| riesgo | impacto | mitigación |
|---|---|---|
| La planitud espectral no detecta saturación con notas sueltas (solo armónicos exactos) | medio | usar fragmentos con acordes; documentado en los tests; evaluar otra métrica en F0001 v0.2 |
| Restos de otros instrumentos en la pista separada sesgan las bandas | alto | promediar varias referencias; elegir fragmentos con guitarra protagonista |
| La conversión dB → puntos de perilla depende de cada amp modelado | medio | tratarla como orientativa hasta tener el catálogo (F0002) |
| Grabar por micrófono del celular agrega la coloración del parlante y la sala | medio | recomendar grabar por línea en el README |
| Diferencias de mezcla/masterización del disco | medio | limitar expectativas: acercarse, no clonar |

**Dependencias:** ninguna para el MVP. Para evaluar: grabaciones reales del
usuario.

**Preguntas abiertas:**

1. ¿Qué métrica de saturación funciona mejor con audio real (planitud, energía
   de armónicos impares, cresta)? — autor
2. ¿Conviene ponderar las bandas según el rango de la guitarra en el
   fragmento? — autor

## 14. Plan de implementación

| # | tarea | requisito(s) | estimación | real |
|---|---|---|---|---|
| 1 | Estructura del repo, docs y plantillas | — | 0,5 d | 0,5 d |
| 2 | Carga de audio (`audio/io.py`) | R-01, R-02 | 0,5 d | hecho |
| 3 | Perfil tonal (`analysis/features.py`) + tests | R-02, R-03 | 0,5 d | hecho |
| 4 | Comparación y promedio + tests | R-04, R-05 | 0,5 d | hecho |
| 5 | Reglas de sugerencias + tests | R-06, R-07 | 0,5 d | hecho |
| 6 | Informe y CLI | R-08 | 0,5 d | hecho |
| 7 | Primera evaluación con 5 canciones reales | R-10, métricas | 1 d | |
| 8 | Calibrar umbrales y actualizar sección 11 | R-06 | 0,5 d | |

## 15. Tests

| escenario | test | tipo | archivo |
|---|---|---|---|
| R-02 silencio | `test_silence_is_rejected` | unitario | `tests/analysis/test_features.py` |
| R-02 estéreo | `test_stereo_is_rejected` | unitario | `tests/analysis/test_features.py` |
| R-03 volumen | `test_levels_do_not_depend_on_volume` | unitario | `tests/analysis/test_features.py` |
| R-04 brillo | `test_brighter_reference_gives_positive_treble_diff` | unitario | `tests/analysis/test_compare.py` |
| R-05 promedio | `test_average_*` | unitario | `tests/analysis/test_compare.py` |
| R-06 medios | `test_eq_suggestion_with_points_and_reason` | unitario | `tests/recommend/test_engine.py` |
| R-06 Gain primero | `test_clipping_and_sustain_means_more_gain_first` | unitario | `tests/recommend/test_engine.py` |
| R-07 umbral | `test_nothing_to_change`; `test_noise_alone_*` | unitario | `tests/recommend/test_engine.py`; `tests/recommend/test_eq_model.py` |
| Flujo completo | `test_all_cases_pass` | evaluación | `tests/evaluation/test_evaluation.py` |
| R-02 archivo inexistente | CLI manual | manual | — |
| Métricas reales | tabla de la sección 11 | evaluación | este documento |

## 16. Resultado

Pendiente.

## 17. Historial

| fecha | versión | autor | cambio |
|---|---|---|---|
| 2026-10-30 | 0.1 | p.bastian.2021@gmail.com | creado; esqueleto funcional con 15 tests |
| 2026-10-30 | 0.2 | p.bastian.2021@gmail.com | informe JSON v0.2 (`summary`); motivos con coma decimal y nombres de banda legibles (F0007) |
| 2026-10-31 | 0.3 | p.bastian.2021@gmail.com | la heurística de reglas se reemplaza por F0009; esta versión obtiene 3/17 en la evaluación nueva |
| 2026-12-23 | 0.4 | p.bastian.2021@gmail.com | se eliminan `recommend/rules.py` y `tests/recommend/test_rules.py`, sin uso desde F0009; R-06 y R-07 quedan cubiertos por los tests de F0009 |
