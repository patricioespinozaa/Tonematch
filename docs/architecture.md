# Arquitectura

## Principio

El análisis no sabe de dónde viene el audio ni a qué equipo van las
sugerencias. Cada capa entrega datos simples (arrays, dataclasses, JSON) a la
siguiente, para poder cambiar la entrada (archivo → en vivo), el equipo
(G1X Four → otra pedalera) o el decisor (reglas → LLM) sin tocar el resto.

```
 entrada            medición              decisión               salida
┌───────────┐   ┌──────────────────┐   ┌──────────────────┐   ┌──────────────┐
│ audio/    │──▶│ analysis/        │──▶│ recommend/       │──▶│ report.py    │
│ io.py     │   │ features.py      │   │ rules.py         │   │ Markdown/JSON│
│ (F0006 en │   │ compare.py       │   │ (F0004: LLM)     │   │ (F0005:      │
│  vivo)    │   │                  │   │        │         │   │  pedal MIDI) │
└───────────┘   └──────────────────┘   └────────┼─────────┘   └──────────────┘
      ▲                                         ▼
 (F0003: separación)                      catalog/ (F0002)
```

## Módulos

| módulo | responsabilidad | no debe |
|---|---|---|
| `audio/io.py` | leer archivos, mono, remuestrear, recortar | analizar ni decidir |
| `analysis/features.py` | `ToneProfile` de una señal | conocer controles de amplificador |
| `analysis/compare.py` | `ToneDiff` entre perfiles; promediar referencias | sugerir cambios |
| `recommend/rules.py` | `ToneDiff` → `Suggestion` sobre controles genéricos | leer archivos ni llamar a la red |
| `catalog/` | efectos y parámetros por dispositivo (JSON) | contener lógica |
| `report.py` | formatear el resultado | calcular |
| `service.py` | caso de uso "comparar", común a CLI y web | formatear ni conocer HTTP |
| `cli.py` | argumentos y errores al usuario en consola | contener lógica de análisis |
| `web/server.py` | servidor local (stdlib), `POST /api/compare`, estáticos | analizar; escuchar fuera de 127.0.0.1 |
| `web/static/` | interfaz (HTML/CSS/JS sin build): Subir, Informe, Iteraciones | calcular medidas (solo muestra el informe) |

## Convenciones de datos

- Audio interno: `numpy.float32`, mono, 44 100 Hz, rango [-1, 1].
- Diferencias: siempre `referencia − mía` (positivo = a mí me falta).
- Niveles de banda: dB relativos a la energía total entre 80 Hz y 10 kHz.
- Perillas: escala 0–100 genérica; el catálogo traduce a rangos reales.
- Informe JSON con `report_version` (hoy 0.2); subirla al cambiar su forma.
  La interfaz web lo consume tal cual.
- Historial de tomas: solo en el navegador (`localStorage`), no en el servidor.

## Flujo de la interfaz web (F0007)

```
navegador ──multipart──▶ web/server.py ──▶ service.run_comparison() ──▶ report.to_dict()
    ▲                         │ (archivos en carpeta temporal, se borran)          │
    └────────── JSON v0.2 ◀───┴────────────────────────────────────────────────────┘
```
