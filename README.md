# tonematch

Compara el sonido de tu guitarra con el de una canción y te dice qué perillas
mover en tu pedalera para acercarte. Pensado para la **Zoom G1X Four**, pero el
análisis sirve para cualquier equipo.

> Estado: v0.3, experimental. Validado con una evaluación de respuesta conocida
> (18/18 casos, sin falsos positivos; ver
> [F0009](docs/features/F0009-analisis-v2.md)). Falta validarlo con grabaciones reales.

## Cómo funciona

1. **Consigue la referencia:** la guitarra aislada de la canción (con
   [Moises](https://moises.ai) o [Demucs](https://github.com/adefossez/demucs))
   o un cover donde la guitarra se escuche sola.
2. **Grábate** tocando el mismo fragmento con tu patch actual.
3. **Compara** desde el navegador:

   ```bash
   tonematch serve
   ```

   Se abre `http://127.0.0.1:8765` con tres vistas:

   - **Subir:** elige tu grabación y una o más referencias desde tu PC (o
     arrástralas) y, si quieres, el fragmento a comparar.
   - **Informe:** qué perillas mover y en qué orden, la diferencia por banda,
     tu perfil de frecuencias frente al de la referencia y cómo se comparan
     saturación, brillo y dinámica. Puedes descargar el informe en JSON.
   - **Iteraciones:** cómo baja la diferencia toma a toma con las mismas
     referencias (se guarda en tu navegador).

4. **Aplica** uno o dos cambios en ToneLib-Zoom o en el pedal, vuelve a grabar
   y sube la nueva toma.

Todo corre en tu computadora: los audios no salen de ella y se borran al
terminar cada análisis.

### Dile qué hay en tu patch

Escribe los bloques en orden, con los valores que conozcas, en **Tu patch**
(en la web) o con `--patch`:

```bash
tonematch compare --mine mi_toma.wav --reference ref.wav \
    --patch "NYC Muff: Sustain=70, Tone=58 > ZNR > FD Spring: Mix=12"
```

Cada cambio indica entonces el bloque, el parámetro y el valor nuevo, por
ejemplo `NYC Muff · Sustain: 70 → 90`. Sirven los nombres del pedal (SUSTN) y
los de ToneLib (Sustain). Para ver los parámetros y rangos de un efecto:
`tonematch catalog "NYC Muff"`.

Zoom no publica a cuántos segundos equivale Decay ni a cuántos Hz equivale
Rate, así que ahí se propone un paso de prueba o se deja al oído.

### Desde la terminal

```bash
tonematch compare --mine mi_toma.wav --reference original_guitarra.wav cover1.wav \
    --start 12 --end 40 --ref-start 61 --ref-end 89 --json informe.json
```

Ejemplo de salida:

```
## Cambios sugeridos

1. Subir Gain ~20 puntos [confianza alta]. La referencia está más saturada: sus picos
   están 8,6 dB más recortados y sus notas sostienen más. Ajusta esto primero.
2. Subir Middle ~35 puntos [confianza baja]. Explica ~5,3 dB de menos en la zona de
   Middle (medios, 400 Hz–1,2 kHz). Revísalo después de ajustar el Gain.
3. Reverb (decay ≈ 1,9 s) [confianza media]. La cola entre notas de la referencia dura
   ~1,9 s y la tuya es seca.
```

## Instalación

Requiere Python 3.10 o superior.

```bash
git clone <url-del-repo> tonematch
cd tonematch
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
tonematch serve
```

En Windows, si `tonematch` no se reconoce, usa `python -m tonematch.cli serve`.
Si el puerto 8765 está ocupado: `tonematch serve --port 8766`.

## Consejos para grabar

- **Graba por línea**, no con el micrófono del celular frente al parlante: la
  sala y el parlante cambian mucho el resultado. Salida de auriculares del
  pedal → entrada de una interfaz de audio, o la salida USB de audio si tu
  configuración la permite.
- **Usa fragmentos de 20 a 60 s.** Con menos de ~15 s las diferencias entre
  tomas en los graves son del mismo orden que un cambio de Bass.
- **Toca el mismo pasaje y en la misma octava** que la referencia. Si no, verás
  un aviso y la ecualización se vuelve mucho más prudente.
- **Incluye alguna pausa y alguna nota larga** si quieres que se midan reverb,
  delay y modulación (en un riff ligado no se pueden separar del ritmo).
- **Varias referencias** (original + covers) se combinan con la mediana: lo que
  tienen en común pesa; en lo que discrepan no se sugiere nada.

## Qué mide y cómo decide

| medida | cómo | para qué |
|---|---|---|
| Curva espectral | 20 tercios de octava, mediana por trama, con su incertidumbre | ecualización |
| Saturación | recorte de picos (factor de cresta) confirmado por el sustain o la inarmonicidad | Gain |
| Dinámica | ataque, sustain y rango de nivel por nota | compresor |
| Reverb | caída de la cola entre notas (RT60 estimado) | reverb |
| Delay | repeticiones en la autocorrelación de los ataques | delay |
| Modulación | oscilación de volumen o de afinación dentro de notas largas | trémolo, chorus |

La ecualización se decide **ajustando** la curva con modelos de Bass, Middle,
Treble y Presence, perilla por perilla, y solo se sugiere lo que supera dos
errores típicos de la medida. Lo que ninguna perilla explica aparece como
**EQ gráfico**. El orden es siempre: Gain → compresor → EQ → efectos.

## Calibración: que aprenda de tu equipo

Por defecto se asume que 10 puntos de una perilla mueven 1,5 dB. Tu equipo
puede ser distinto, y hay dos formas de medirlo:

- **Automática:** en el informe, marca **Aplicado** en las perillas que
  muevas. Al subir la toma siguiente con las mismas referencias, tonematch
  mide cuánto cambió realmente el sonido y ajusta la escala.
- **Barrido:** graba el mismo riff con una perilla en varias posiciones:

  ```bash
  tonematch calibrate --control middle --take mid30.wav=30 --take mid50.wav=50 \
      --take mid70.wav=70 --profile "MS 800"
  ```

Se guarda en `~/.tonematch/calibration.json` (solo números, nunca audio).
Usa `--profile` para tener una calibración por amplificador.

## Evaluación

```bash
tonematch evaluate
```

Genera tomas sintéticas con cambios conocidos (EQ, saturación, compresor,
reverb, delay, trémolo, chorus, otra toma, otra octava, referencias en
desacuerdo) y comprueba qué sugiere el algoritmo. Resultado actual: 18/18
casos, 0 falsos positivos y 3,3 puntos de error medio en EQ (la versión 0.2
obtenía 3/17, con 14 falsos positivos y 21 puntos de error).

## Limitaciones

- No clona un sonido: la mezcla, el doblado de guitarras y la masterización
  del disco no se reproducen con un pedal. El objetivo es acercarse.
- Tu guitarra y tus pastillas importan tanto como el patch.
- Validado con audio sintético; falta validarlo con grabaciones reales.
- Un limitador de mastering en la referencia puede parecer "más saturación".
- Limitaciones conocidas (medidas en la evaluación): un cambio de Bass de
  6 dB no se detecta con tomas de 12 s (sí con 24 s); el delay no se detecta
  con notas ligadas ni junto con una reverb larga.
- Las formas de las perillas son genéricas, no las de cada ampli del pedal; la
  calibración corrige la escala, no la forma.

## Hoja de ruta

Separación automática con Demucs, recomendaciones con
LLM, escritura al pedal por MIDI, modo en vivo y evaluación con grabaciones
reales. Detalle en
[`docs/README.md`](docs/README.md).

## Contribuir

Lee [`docs/workflow.md`](docs/workflow.md) (pasos de cada feature),
[`CLAUDE.md`](CLAUDE.md) (reglas del proyecto) y
[`docs/README.md`](docs/README.md) (cómo documentar features, fixes,
auditorías y decisiones). Nunca subas audio con derechos de autor al
repositorio.

## Aviso

No está afiliado a Zoom Corporation ni a ToneLib. "Zoom", "G1X Four" y
"ToneLib" son marcas de sus respectivos dueños.

## Licencia

MIT. Ver [`LICENSE`](LICENSE).
