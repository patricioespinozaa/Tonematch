# Arquitectura

## Principio

El análisis no sabe de dónde viene el audio ni a qué equipo van las
sugerencias. Cada capa entrega datos simples (arrays, dataclasses, JSON) a la
siguiente, para poder cambiar la entrada (archivo → en vivo), el equipo
(G1X Four → otra pedalera) o el decisor (ajuste por modelos → LLM) sin tocar el resto.

```
 entrada            medición              decisión               salida
┌───────────┐   ┌──────────────────┐   ┌──────────────────┐   ┌──────────────┐
│ audio/    │──▶│ analysis/        │──▶│ recommend/       │──▶│ report.py    │
│ io.py     │   │ features.py      │   │ engine.py        │   │ Markdown/JSON│
│ (F0006 en │   │ compare.py       │   │ eq_model.py      │   │ (F0005:      │
│  vivo)    │   │                  │   │ calibration.py   │   │  pedal MIDI) │
│           │   │                  │   │ (F0004: LLM)     │   │              │
└───────────┘   └──────────────────┘   └────────┬─────────┘   └──────────────┘
      ▲                                         ▼
 (F0003: separación)                      catalog/ (F0002)
```

## Módulos

`tests/test_architecture.py` comprueba qué capa puede importar a cuál. Una carpeta
nueva se agrega ahí y en esta tabla.

| módulo | responsabilidad | no debe |
|---|---|---|
| `audio/io.py` | leer archivos, mono, remuestrear, recortar | analizar ni decidir |
| `analysis/frames.py` | ventaneo y espectros comunes | — |
| `analysis/spectrum.py` | curva en tercios de octava (mediana) y su ruido | conocer perillas |
| `analysis/pitch.py` | f0 por trama (YIN) | — |
| `analysis/harmonics.py` | riqueza armónica, inarmonicidad | — |
| `analysis/dynamics.py` | ataques, sustain, rango, cola (RT60), silencios secos | — |
| `analysis/effects.py` | autocorrelación de ataques (delay), modulación en notas largas | — |
| `analysis/features.py` | `ToneProfile`: junta todas las medidas | conocer controles de amplificador |
| `analysis/compare.py` | `ToneDiff`: referencia − mía, mediana de refs, incertidumbre, registro | sugerir cambios |
| `recommend/eq_model.py` | formas de cada perilla y ajuste robusto con selección | decidir el orden ni redactar |
| `recommend/calibration.py` | dB por 10 puntos por perilla: barrido y aprendizaje; persistencia | leer audio |
| `recommend/engine.py` | `ToneDiff` → `Suggestion` (Gain, compresor, EQ, EQ gráfico, efectos) | leer archivos ni llamar a la red |
| `recommend/device.py` | `Suggestion` + patch → bloque y parámetro reales (F0002) | leer archivos ni cambiar qué se sugiere |
| `evaluation/` | guitarra sintética, efectos con parámetros conocidos, casos y runner | usarse en producción |
| `catalog/` | efectos y parámetros por dispositivo (JSON); `loader.py` los valida y `patch.py` lee el patch escrito como texto | decidir qué sugerir |
| `report.py` | formatear el resultado (JSON estricto v0.4, Markdown) | calcular |
| `service.py` | caso de uso "comparar" y aprendizaje, común a CLI, web y evaluación | formatear ni conocer HTTP |
| `cli.py` | analyze, compare, calibrate, catalog, evaluate, serve | contener lógica de análisis |
| `web/server.py` | servidor local (stdlib), `POST /api/compare` (+ `learn`), estáticos | analizar; escuchar fuera de 127.0.0.1 |
| `web/static/` | interfaz (HTML/CSS/JS sin build) | calcular medidas (solo muestra el informe) |

## Flujo de decisión (F0009)

```
perfil (mío) ─┐
perfiles (refs) ─┴─▶ compare: mediana, σ = ruido mío ⊕ ruido refs ⊕ desacuerdo, pesos por registro
                      └─▶ engine: Gain (cresta+sustain) → Compresor → ajuste EQ (σ ×1,5 si hay
                          efectos distintos) → EQ gráfico (residuo) → efectos → notas/avisos
                            └─▶ device: cada sugerencia → bloque · parámetro · valor (catálogo + patch)
```

## Convenciones de datos

- Audio interno: `numpy.float32`, mono, 44 100 Hz, rango [-1, 1].
- Diferencias: siempre `referencia − mía` (positivo = a mí me falta).
- Curva: 20 tercios de octava (100 Hz–8 kHz), dB, media ponderada cero (forma, no volumen).
- Incertidumbre: σ por banda; las decisiones se toman en errores típicos, no en dB fijos.
- Bandas amplias (5): dB relativos a la energía total entre 80 Hz y 10 kHz (interfaz).
- Perillas: escala 0–100 genérica; la calibración da los dB por 10 puntos; `recommend/device.py` los traduce al rango real de cada parámetro.
- Informe JSON estricto (sin NaN/Infinity) con `report_version` (hoy 0.4); subirla al cambiar su forma.
  La interfaz web lo consume tal cual.
- Historial de tomas: solo en el navegador (`localStorage`), no en el servidor.

## Flujo de la interfaz web (F0007)

```
navegador ──multipart──▶ web/server.py ──▶ service.run_comparison() ──▶ report.to_dict()
    ▲                         │ (archivos en carpeta temporal, se borran)          │
    └────────── JSON v0.4 ◀───┴────────────────────────────────────────────────────┘
```
