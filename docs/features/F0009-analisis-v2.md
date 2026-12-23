# F0009 — Análisis v2: medidas robustas, ajuste por modelos, calibración y efectos

| campo | valor |
|---|---|
| **Estado** | `implementada` (v0.3.0) |
| **Tipo** | feature |
| **Autor** | p.bastian.2021@gmail.com |
| **Revisor** | auto-revisión |
| **Creado** | 2026-10-31 |
| **Última actualización** | 2026-12-23 |
| **Versión del documento** | 1.1 |
| **Módulo** | análisis · recomendaciones · calibración · evaluación · web · CLI |
| **Cambio OpenSpec** | N/A |
| **Issue** | — |
| **Rama / PR** | — |
| **Relacionado** | F0001 (reemplaza su heurística), F0007 (interfaz), ADR-0002, ADR-0003 |

## 0. Resumen

Las sugerencias ahora se basan en mediciones mucho más fiables: se compara la
forma del espectro con 20 bandas y su incertidumbre, se calcula qué
combinación mínima de perillas explica la diferencia, se distingue saturación
de compresión, y se detectan reverb, delay, trémolo y chorus. La herramienta
aprende cuánto mueve cada perilla en tu equipo a medida que marcas los cambios
como aplicados. En la evaluación con respuesta conocida pasa de 3/17 a 17/17
casos sin falsos positivos.

## 1. Contexto y problema

- **Problema:** la heurística de F0001 (5 bandas, umbral fijo de 2 dB, una
  regla por banda, planitud como saturación) sugería cambios equivocados con
  frecuencia: confundía una toma distinta con un cambio de tono, repartía un
  mismo efecto entre perillas vecinas y no detectaba efectos temporales.
- **Estado actual:** F0001 v0.2.
- **Evidencia:** la evaluación de este documento (§11) sobre v0.2: 3/17
  casos, 14 falsos positivos, 21 puntos de error medio en EQ. Antes de esta
  feature no había forma de medirlo.

## 2. Objetivo y métricas de éxito

Al terminar, el músico recibe sugerencias que solo aparecen cuando la
diferencia supera la incertidumbre de la medida, con el tamaño correcto y en
el orden correcto, y el proyecto tiene una evaluación automática que lo
demuestra.

| métrica | v0.2 | objetivo | v0.3 | cómo se mide |
|---|---|---|---|---|
| Casos correctos (evaluación) | 3/17 | ≥ 15/17 | **17/17** | `tonematch evaluate` |
| Falsos positivos | 14 | 0 | **0** | ídem |
| Error medio de EQ | 21,0 pts | ≤ 10 pts | **3,3 pts** | ídem (puntos 0–100) |
| Calibración de la incertidumbre (RMS de z, tomas del mismo patch) | — | 0,8–1,2 | **0,97** | script de §11 |
| Tiempo, 30 s + 2 referencias | < 1 s | < 10 s | **2,6 s** | cronómetro |

## 3. Usuarios

| usuario | qué necesita | qué cambia para él |
|---|---|---|
| Músico | sugerencias en las que pueda confiar | menos ruido, confianza por sugerencia, avisos, efectos, calibración automática |
| Contribuidor | saber si un cambio mejora o empeora | `tonematch evaluate` y test `slow` que la ejecuta |
| Sistema / LLM (F0004) | datos ricos y estables | informe v0.3 con curva, ajuste, carácter, efectos |

## 4. Alcance

### 4.1 Incluido

0. **Evaluación con respuesta conocida** (`evaluation/`): guitarra sintética
   (Karplus-Strong), patches con filtros RBJ, compresor, drive, reverb, delay,
   trémolo y chorus; 20 casos (17 puntuados + 3 limitaciones conocidas).
1. **Curva espectral** en 20 tercios de octava (100 Hz–8 kHz), filtros
   solapados, mediana en dB, normalizada, con **ruido de medida por banda**.
2. **Ajuste por modelos** de Bass/Middle/Treble/Presence: mínimos cuadrados
   ponderados 1/σ², robustos (Huber), con **selección hacia adelante**, error
   típico por perilla y residuo.
3. **Saturación** por recorte (factor de cresta) confirmada con sustain o
   inarmonicidad (altura con YIN).
4. **Dinámica por nota**: ataque, sustain (0 a −10 dB), rango de nivel;
   distingue compresor de gain.
5. **Umbral adaptativo**: ruido de ambas tomas + desacuerdo entre referencias
   + penalización por registro distinto + penalización si hay efectos
   temporales distintos. Referencias combinadas por mediana.
6. **Calibración**: barrido (`tonematch calibrate`) y aprendizaje desde
   Iteraciones con las casillas "Aplicado". Persistida por perfil.
7. **Efectos**: reverb (cola entre notas → RT60), delay (autocorrelación de
   ataques), trémolo (volumen) y chorus/vibrato (afinación de parciales),
   medidos dentro de notas sostenidas.
- Informe v0.3, interfaz (curva, efectos, avisos, confianza, calibración) y CLI.

### 4.2 Fuera de alcance

- Modelos específicos de cada amplificador del G1X Four (F0002).
- Recomendaciones con LLM (F0004).
- Separar la guitarra de una mezcla (F0003).
- Detectar el tipo exacto de efecto de modulación (chorus vs flanger vs
  phaser) o su profundidad en unidades del pedal.

### 4.3 Después (backlog)

- Delay con notas ligadas o junto con reverb larga (ver §13).
- Evaluación con grabaciones reales del usuario (pares con cambios
  conocidos hechos en el pedal).
- Detectar más de una sugerencia de EQ en la primera iteración cuando la
  segunda está justo bajo el umbral (hoy aparece en la toma siguiente).

## 5. Requisitos

| ID | requisito | tipo | prioridad |
|---|---|---|---|
| R-01 | DEBE existir una evaluación con respuesta conocida ejecutable con `tonematch evaluate` y en los tests. | funcional | Must |
| R-02 | El perfil DEBE incluir una curva de 20 bandas normalizada e invariante al volumen, con incertidumbre por banda. | funcional | Must |
| R-03 | Con varias referencias DEBE usarse la mediana y su dispersión DEBE sumarse a la incertidumbre. | funcional | Must |
| R-04 | Las sugerencias de EQ DEBEN salir de un ajuste por modelos de perilla y solo si superan 2 errores típicos y la mejora mínima de χ². | funcional | Must |
| R-05 | Lo que las perillas no explican DEBE ofrecerse como EQ gráfico solo si supera 3,5 σ. | funcional | Should |
| R-06 | La saturación DEBE distinguirse de la compresión. | funcional | Must |
| R-07 | DEBEN detectarse reverb, delay y modulación cuando la toma lo permita, y explicarse cuándo no se pudo medir. | funcional | Should |
| R-08 | Tocar en otro registro DEBE generar un aviso y exigir más evidencia para la EQ. | funcional | Must |
| R-09 | La calibración DEBE poder obtenerse por barrido y aprenderse de tomas sucesivas, sin aprender si se movió Gain/compresor/efectos a la vez. | funcional | Should |
| R-10 | El informe DEBE ser JSON estricto (sin NaN/Infinity), versión 0.3. | no funcional | Must |
| R-11 | 30 s de audio con 2 referencias en < 10 s. | no funcional | Should |
| R-12 | Sin dependencias nuevas (solo NumPy y SciPy). | no funcional | Must |

## 6. Escenarios y criterios de aceptación

Los casos de la evaluación son los escenarios (`evaluation/cases.py`); cada uno
declara qué debe sugerirse, qué se tolera y qué no:

```
R-04 · eq_middle_up      DADO +6 dB de medios en la referencia    ENTONCES subir Middle (truth 40 pts, obtenido 35)
R-04 · eq_combo          DADO +4,5 graves y −4,5 agudos           ENTONCES subir Bass y bajar Treble, nada más
R-03 · refs_disagree     DADO refs que coinciden en medios y discrepan en agudos ENTONCES solo Middle
R-06 · drive_up/down     DADO más/menos recorte                   ENTONCES Gain primero, EQ marcada "después del Gain"
R-06 · compression       DADO compresor en la referencia          ENTONCES Compresor, no Gain
R-07 · reverb_more       DADO reverb 1,8 s                        ENTONCES Reverb, decay ≈ 1,9 s
R-07 · delay             DADO delay 375 ms (staccato)             ENTONCES Delay ≈ 375 ms
R-07 · tremolo / chorus  DADO trémolo 5 Hz / chorus 1 Hz          ENTONCES Modulación a 5,00 / 1,00 Hz
R-04 · same_tone_*       DADO mismo patch, otra toma/acordes      ENTONCES ninguna sugerencia
R-08 · same_tone_other_octave DADO una octava más arriba          ENTONCES aviso de registro y ninguna EQ
R-10 · informe           DADO una perilla no seleccionada         ENTONCES su error típico es null, no Infinity
```

## 7. Diseño de la solución

```
audio ──▶ analysis/features.analyze()
            ├─ spectrum: filtros 1/3 oct → dB por trama → mediana + ruido (bloques y notas)
            ├─ pitch.yin → f0, registro       ├─ harmonics → riqueza, inarmonicidad
            ├─ dynamics → ataque, sustain, rango, cola (RT60), silencios secos, ataques
            └─ effects → autocorrelación de ataques; modulación en notas sostenidas
        ──▶ analysis/compare.compare(mine, refs)   (mediana, σ total, pesos por registro)
        ──▶ recommend/engine.recommend(diff, calibration)
            ├─ _drive (cresta + sustain/inarmonicidad) → Gain primero
            ├─ _compressor (rango + sustain, sin recorte)
            ├─ eq_model.fit_eq (Huber + selección hacia adelante, σ ×1,5 si hay efectos distintos)
            ├─ _graphic_eq (residuo > 3,5 σ)
            └─ _effects (reverb, delay, modulación) + notas de lo no medible
        ──▶ report.to_dict (v0.3, JSON estricto)
```

`service.py` aplica el aprendizaje de calibración antes de recomendar cuando
llega una `LearnInput` (desde la web) y la CLI permite `calibrate`.

## 8. Contratos y datos

### 8.1 Interfaz

| comando o función | entrada | salida | errores | consumidor |
|---|---|---|---|---|
| `tonematch evaluate [--json F]` | — | tabla Markdown; código 1 si falla un caso puntuado | — | contribuidor, CI |
| `tonematch calibrate --control C --take f=pos ×2+ [--profile P] [--calibration F]` | barrido | escala y archivo guardado | código 2 | músico |
| `tonematch compare … [--calibration F] [--profile P] [--no-calibration]` | igual que antes | informe v0.3 | igual | músico |
| `tonematch serve [--calibration F] [--profile P]` | — | servidor | igual | músico |
| `POST /api/compare` campo `learn` (opcional, JSON) | `{previous_mine_curve[20], applied:[{control_id, points}], other_changes}` | informe con `calibration.learned_now` | 400 "Datos de aprendizaje inválidos." | `app.js` |
| `service.compare_arrays(mine, refs, sr, calibration=, learn=)` | arrays | `ComparisonResult` | `AnalysisError` | evaluación, tests |

### 8.2 Formatos de datos

| estructura | cambio | versión | compatibilidad |
|---|---|---|---|
| Informe JSON | + `curve`, `eq_fit`, `character`, `effects`, `calibration`, `warnings`, `notes`, `references`; `summary` + `distance_db`, `band_thresholds_db`, `explained_pct`; sugerencias + `control_id`, `category`, `value`, `value_num`, `confidence`, `after_gain` | 0.3 | agrega campos; `band_db`, `crest_db`, etc. siguen; JSON estricto |
| Calibración `~/.tonematch/calibration.json` | nuevo: `profiles.<nombre>.{scales, observations, history}` | — | — |
| Historial del navegador | + `distance_db`, `thresholds`, `mine_curve`, `moves`, `applied`, `id` | v1 (mismo key) | tomas viejas siguen mostrándose |

### 8.3 Entradas y salidas

| entrada o salida | ubicación | formato | volumen |
|---|---|---|---|
| Calibración | `~/.tonematch/calibration.json` (o `--calibration`) | JSON, solo números | < 20 KB |
| Resultados de evaluación | consola / `--json` | Markdown / JSON | < 50 KB |

## 9. Interfaz y experiencia de uso

- Informe: avisos arriba; KPIs (cambios, distancia de tono, % corregible con
  perillas, empieza por); sugerencias con confianza (alta/media/baja); **curva
  de diferencia** (referencia − tú ± incertidumbre y, punteada, lo que
  corrigen las perillas); bandas con umbral propio; carácter (saturación por
  cresta, brillo, sustain); **efectos** (reverb, delay, modulación) con notas
  de lo no medible; línea de calibración.
- Iteraciones: "Distancia de tono" y qué marcaste como aplicado en cada toma.
- Al subir una toma con las mismas referencias, si en la anterior marcaste
  perillas EQ como aplicadas, se envía `learn` y la calibración se actualiza.
- Escalas de los medidores (orientativas): saturación por cresta 20→3 dB;
  brillo 200 Hz–4 kHz log; sustain 80→1 dB/s log.

## 10. Decisiones

| # | decisión | alternativa descartada | por qué | quién / cuándo |
|---|---|---|---|---|
| 1 | Evaluación sintética con respuesta conocida antes de tocar el algoritmo | ajustar "a ojo" con audio real | sin verdad conocida no se puede medir el error; el audio real llega después (backlog) | autor, 2026-10-31 |
| 2 | Filtros RBJ en la evaluación, formas distintas en el modelo | mismas formas en ambos | la evaluación incluye error de modelo, como un amplificador real | autor |
| 3 | Mediana en dB por banda | media de potencia | robusta a notas fuertes y restos de otros instrumentos | autor |
| 4 | Ruido = máx(bloques, tramas/√notas×0,5) | solo bloques | los bloques subestimaban la variación entre tomas; 0,5 calibrado (RMS z = 0,97) | autor |
| 5 | Selección hacia adelante + Huber | ajuste conjunto de 4 perillas | perillas solapadas daban errores de ±15 pts y nada significativo; v0.3: 3,3 pts | autor |
| 6 | Umbral Δχ² = 5 | 4 o 6 | percentil ≈ 97 de la distribución nula medida con 24 pares del mismo patch | autor |
| 7 | Saturación por cresta + sustain/inarmonicidad | planitud espectral, riqueza armónica | planitud fallaba con notas sueltas; riqueza no discriminaba; el compresor sube la cresta y el recorte la baja | autor |
| 8 | Modulación solo en notas sostenidas y por afinación de parciales | envolvente global / bandas | el ritmo del riff daba falsos positivos; el peine del chorus se promedia dentro de cada banda | autor |
| 9 | Efectos distintos ⇒ σ ×1,5 y aviso "ajusta primero el efecto" | ignorar | ecos y colas cambian la mediana espectral (falso "subir Bass" con delay) | autor |
| 10 | No forzar casos difíciles: limitaciones conocidas documentadas | bajar umbrales | bajar umbrales generaba falsos positivos | autor |

## 11. IA / ML y heurísticas de audio

- **Componentes:** DSP determinista + mínimos cuadrados (no hay modelos
  entrenados ni LLM). Constantes al inicio de `recommend/engine.py`,
  `recommend/eq_model.py`, `analysis/spectrum.py`, `analysis/compare.py`.
- **Evaluación:** `tonematch evaluate` (tomas de 12 s; 24 s en
  `eq_bass_down`). Resultado v0.3 frente a v0.2 sobre los mismos casos:

| caso | v0.2 | v0.3 | sugerido (v0.3) |
|---|---|---|---|
| eq_middle_up | ✗ | ✓ | subir Middle 35 (verdad 40) |
| eq_bass_down (24 s) | ✗ | ✓ | bajar Bass 35 (40) |
| eq_treble_up | ✗ | ✓ | subir Treble 40 (40) |
| eq_presence_down | ✗ | ✓ | bajar Presence 40 (40) |
| eq_combo | ✗ | ✓ | subir Bass 35, bajar Treble 35 (30/30) |
| drive_up / drive_down / drive_up_chords | ✗ | ✓ | Gain ±20/30 |
| compression | ✗ | ✓ | Compresor |
| reverb_more | ✗ | ✓ | Reverb ≈ 1,9 s (1,8) |
| delay | ✗ | ✓ | Delay ≈ 375 ms (375) |
| tremolo / chorus | ✗ | ✓ | 5,00 Hz (5) / 1,00 Hz (1) |
| same_tone_other_take / _chords | ✓ | ✓ | nada |
| same_tone_other_octave | ✗ | ✓ | nada + aviso de registro |
| refs_disagree | ✗ | ✓ | subir Middle 35 |
| **Total** | **3/17, 14 FP, 21,0 pts** | **17/17, 0 FP, 3,3 pts** | |

- **2026-12-23 ([B0001](../fixes/B0001-reverb-falsa-notas-cortas.md)):** una toma es seca si tiene
  al menos 3 silencios secos (`MIN_DRY_GAPS`) y al menos tantos como colas. Se
  agrega el caso `same_tone_staccato`. Resultado: 18/18, 0 FP, 3,3 pts.
- **Calibración de la incertidumbre:** 15 pares de tomas del mismo patch
  (riff, acordes, staccato): RMS de z = 0,97, |z| > 2 en 4,7 % de las bandas
  (esperado 4,6 %). Distribución nula de Δχ² (24 pares): mediana 0,75,
  p90 2,7, p95 4,0, máx 5,8 → umbral 5.
- **Calibración de perillas:** barrido sintético con 2,5 dB/10 pts verdaderos:
  estimado 2,25–2,74. Aprendizaje desde dos tomas: 1,9 (sesgo por diferencia de
  forma; se corrige con más observaciones).
- **Costo:** solo CPU local; 2,6 s para 30 s + 2 referencias.
- **Reproducibilidad:** todo es determinista (semillas fijas). `pytest`
  incluye la evaluación completa (`-m "not slow"` para saltarla).

## 12. Seguridad, derechos y equipo

- La calibración guarda solo números en el equipo del usuario; nunca audio.
- El campo `learn` se valida (longitud, rangos, controles conocidos).
- La evaluación usa audio 100 % sintético.
- No hay red ni escritura al pedal.

## 13. Riesgos, dependencias y preguntas abiertas

| riesgo | impacto | mitigación |
|---|---|---|
| La evaluación es sintética: el audio real (mezclas, separación, mastering) puede comportarse distinto | alto | backlog: pares reales con cambios conocidos; umbrales basados en incertidumbre medida, no fijos |
| Mastering con limitador baja la cresta de la referencia y puede sugerir más Gain | medio | la regla exige sustain o inarmonicidad salvo diferencias grandes; confianza "media" |
| Shelf de graves de −6 dB no se detecta con 12 s (limitación conocida) | medio | recomendar fragmentos ≥ 20 s; se detecta con 24 s |
| Delay con notas ligadas o con reverb larga no se detecta (limitaciones conocidas) | medio | nota explicativa; recomendar un pasaje con pausas |
| Formas de perilla genéricas | medio | calibración por barrido / aprendizaje; F0002 con formas por amplificador |

**Preguntas abiertas:**

1. ¿Qué formas usan los modelos de amplificador del G1X Four? — F0002.
2. ¿Conviene ofrecer el barrido de calibración guiado en la interfaz? — autor.

## 14. Plan de implementación

| # | tarea | requisito(s) | estimación | real |
|---|---|---|---|---|
| 1 | Sintetizador, efectos, casos y línea base v0.2 | R-01 | 0,5 d | 0,5 d |
| 2 | Curva, ruido, YIN, armónicos, dinámica, efectos | R-02, R-06, R-07 | 1 d | 1 d |
| 3 | Comparación con incertidumbre y registro | R-03, R-08 | 0,5 d | 0,5 d |
| 4 | Ajuste por modelos, selección, Huber; calibración del umbral | R-04, R-05 | 0,5 d | 1 d |
| 5 | Calibración (barrido y aprendizaje) | R-09 | 0,5 d | 0,5 d |
| 6 | Motor, informe v0.3, servicio, CLI | R-10 | 0,5 d | 0,5 d |
| 7 | Interfaz y prueba en navegador | §9 | 0,5 d | 0,5 d |
| 8 | Tests y documentación | todos | 0,5 d | 0,5 d |

## 15. Tests

| escenario | test | tipo | archivo |
|---|---|---|---|
| Evaluación completa | `test_all_cases_pass` | evaluación (`slow`) | `tests/evaluation/test_evaluation.py` |
| Reglas de puntuación | `test_scoring_rules` | unitario | ídem |
| R-02 | `test_v2_profile_*`, `test_curve_does_not_depend_on_volume` | unitario | `tests/analysis/test_features.py` |
| R-03, R-08 | `test_reference_disagreement_*`, `test_other_octave_*` | integración | `tests/analysis/test_compare.py` |
| YIN | `test_yin_*` | unitario | `tests/analysis/test_pitch.py` |
| Dinámica, RT60 | `test_*` | integración | `tests/analysis/test_dynamics.py` |
| Delay, trémolo | `test_*` | integración | `tests/analysis/test_effects.py` |
| R-04, R-05 | `test_recovers_*`, `test_noise_alone_*`, `test_single_outlier_*` | unitario | `tests/recommend/test_eq_model.py` |
| R-06, R-07 | `test_*` | unitario | `tests/recommend/test_engine.py` |
| R-09 | `test_sweep_*`, `test_learning_*`, `test_save_and_load_*` | unitario | `tests/recommend/test_calibration.py` |
| R-09, R-10 | `test_learning_updates_*`, JSON estricto | integración | `tests/test_service.py` |
| Web `learn` | `test_learning_from_previous_take_*`, `test_invalid_learn_*` | integración | `tests/web/test_server.py` |
| CLI | `test_calibrate_*`, `test_compare_prints_report` | integración | `tests/test_cli.py` |
| Interfaz | flujo de 3 tomas (aprendizaje, efectos) a 1280 y 390 px | manual | 2026-10-31, OK |

## 16. Resultado

- **Qué se entregó:** sugerencias mucho más precisas y prudentes, detección de
  efectos (reverb, delay, trémolo, chorus), una curva que muestra qué arreglan
  las perillas y qué no, y una calibración que aprende de tu equipo. Todo
  medido: de 3/17 a 17/17 casos y sin falsos positivos.
- **Diferencias con el plan:** la riqueza armónica y la modulación de brillo
  no discriminaban y se reemplazaron (cresta + sustain; afinación de
  parciales). Se agregó la penalización por efectos distintos y el análisis
  de la distribución nula para fijar el umbral.
- **Deuda técnica:** sin evaluación con audio real; tres limitaciones
  conocidas (§13).
- **Docs actualizados:** `README.md`, `CLAUDE.md`, `docs/README.md`,
  `docs/architecture.md`, ADR-0003, F0001, F0007.

## 17. Historial

| fecha | versión | autor | cambio |
|---|---|---|---|
| 2026-10-31 | 0.1 | p.bastian.2021@gmail.com | creado a partir de la propuesta de mejoras |
| 2026-10-31 | 1.0 | p.bastian.2021@gmail.com | implementado; evaluación 17/17, 68 tests |
| 2026-12-23 | 1.1 | p.bastian.2021@gmail.com | B0001: reverb falsa con notas cortas; caso `same_tone_staccato`, evaluación 18/18 |
