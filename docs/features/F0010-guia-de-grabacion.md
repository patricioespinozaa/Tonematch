# Guía de grabación para F0010

Vas a grabar 18 tomas de unos 35 segundos. Cada una cambia **una sola cosa**
del patch, así se puede comprobar si tonematch la descubre. Si tienes poco
tiempo, graba solo el bloque 1: ya sirve.

## 1. Conexión

- Cable de la salida OUTPUT del pedal a la entrada de una interfaz de audio.
  El USB del G1X Four sirve para el editor y MIDI; el manual no lo describe
  como salida de audio.
- El amplificador real no participa. No grabes con micrófono.
- Graba en WAV, 44,1 o 48 kHz. Sin normalizar, sin reducción de ruido y sin
  efectos del programa de grabación.

## 2. Patch base

Un patch nuevo con **un solo bloque: MS 800**.

| Gain | Bass | Middle | Treble | Presence |
|---|---|---|---|---|
| 40 | 50 | 50 | 50 | 50 |

- Sin ZNR, sin compresor, sin delay y sin reverb.
- Si usas otro simulador de ampli o una perilla no va de 0 a 100, anótalo.
- Misma guitarra, misma pastilla (puente), volumen y tono al 10, misma púa.
- No muevas el pedal de expresión durante la sesión.

## 3. Nivel

1. Pon Gain en 90 y toca fuerte.
2. Ajusta la entrada de la interfaz para que los picos queden entre −12 y
   −6 dBFS.
3. Vuelve a Gain 40 y **no toques más** ese ajuste.

Si una toma llega a 0 dBFS, no sirve: el recorte se confunde con más Gain. Baja
el Volume del MS 800, repítela y anótalo. El volumen general no afecta la
comparación; el recorte sí.

## 4. Qué tocar

Metrónomo a **100 BPM en auriculares**, desde el celular. No uses los ritmos
del pedal, porque salen por la misma salida y quedarían grabados.

| patrón | qué tocas | para qué |
|---|---|---|
| `riff` | corcheas seguidas en las cuerdas 6ª, 5ª y 4ª, sin palm mute | perillas y Gain |
| `corto` | una nota por negra, apagada enseguida con la mano, dejando silencio | compresor, reverb, delay |
| `largo` | un power chord cada 4 tiempos, dejándolo sonar | trémolo, chorus |

- Inventa un riff simple y toca **siempre el mismo**, en la misma posición.
- Toca al menos 30 segundos seguidos. Un cambio de Bass no siempre se detecta
  con 12.
- Toca cada toma de nuevo. No copies ni edites una toma anterior.

## 5. Las tomas

Antes de cada toma, vuelve al patch base y haz solo el cambio indicado.

**Bloque 1: perillas (7 tomas, lo más importante)**

| archivo | cambio |
|---|---|
| `riff_base_1.wav` | ninguno |
| `riff_middle_90.wav` | Middle 50 → 90 |
| `riff_bass_10.wav` | Bass 50 → 10 |
| `riff_treble_90.wav` | Treble 50 → 90 |
| `riff_presence_10.wav` | Presence 50 → 10 |
| `riff_gain_90.wav` | Gain 40 → 90 |
| `riff_base_2.wav` | ninguno, al final |

**Bloque 2: notas cortas (5 tomas)**

| archivo | cambio |
|---|---|
| `corto_base_1.wav` | ninguno |
| `corto_comp_on.wav` | agrega Comp, con Sense alto |
| `corto_reverb_on.wav` | agrega Room, con Decay y Mix altos |
| `corto_delay_375.wav` | agrega TapeEcho: Time 375 ms, F.B. y Mix cerca de la mitad |
| `corto_base_2.wav` | ninguno, al final |

**Bloque 3: notas largas (4 tomas)**

| archivo | cambio |
|---|---|
| `largo_base_1.wav` | ninguno |
| `largo_tremolo_on.wav` | agrega Tremolo, con Depth alto |
| `largo_chorus_on.wav` | agrega Chorus, con Depth y Mix altos (opcional si no cabe en la memoria) |
| `largo_base_2.wav` | ninguno, al final |

**Bloque 4: límites conocidos (2 tomas)**

Se espera que tonematch falle aquí. Sirven para saber si también pasa con
audio real, y no cuentan como error.

| archivo | cambio |
|---|---|
| `riff_delay_375.wav` | el mismo TapeEcho, con el riff ligado |
| `corto_delay-reverb_on.wav` | TapeEcho y Room a la vez, con notas cortas |

El tercer límite, Bass con 12 segundos, no necesita otra toma: se recortan las
del bloque 1.

## 6. Cómo anotar

Copia [`F0010-tomas.csv`](F0010-tomas.csv). Ya trae una fila por toma. Solo:

- corrige `valor_base` y `valor_toma` si usaste otros números;
- en `notas`, escribe los parámetros del efecto (por ejemplo
  `Room Decay 80 Mix 50`) y cualquier cosa rara: un error al tocar, un corte,
  un ajuste de Volume;
- borra las filas que no grabaste.

Agrega en un mensaje la guitarra, la pastilla, la interfaz y el firmware del
pedal.

## 7. Entrega

Comparte los WAV y el CSV en el hilo del proyecto. No los subas al
repositorio. Si quieres mirar un resultado antes:

```bash
tonematch compare --mine riff_base_1.wav --reference riff_middle_90.wav --no-calibration
```

Debería sugerir subir Middle.
