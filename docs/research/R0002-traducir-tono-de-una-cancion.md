# R0002 — ¿Cómo se traduce el tono de una canción a una configuración repetible para mi equipo?

| campo | valor |
|---|---|
| **Estado** | `concluida` |
| **Autor** | p.bastian.2021@gmail.com |
| **Fecha** | 2026-11-29 a 2026-12-23 |
| **Tiempo asignado** | sin límite fijo: se hizo canción por canción mientras se tocaban |
| **Alimenta a** | F0011 (fichas de canción), F0012 (practicador de tablaturas), F0002 (catálogo del G1X Four) |

## 1. Pregunta

¿Qué pasos y qué datos hacen falta para pasar de "quiero sonar como esta
canción" a una configuración de amplificador y pedal que se pueda guardar,
repetir y ajustar? De la respuesta depende qué guarda una ficha de canción
(F0011) y qué necesita una herramienta para practicar la parte (F0012).

## 2. Qué ya se sabe

- **Equipo usado:** Ibanez GRX120SP (humbuckers), Zoom G1X Four (firmware
  2.00, 50 memorias, hasta 5 efectos por patch) y un amplificador Freeman
  GA-20RT (Gain, Volume, Treble, Middle, Bass, Reverb y canal Clean/Drive; sin
  memoria).
- **Editor del pedal:** ToneLib Zoom 4.3.1 (freeware) muestra la cadena, los
  parámetros de cada bloque y el uso de memoria. Zoom Guitar Lab hace lo mismo,
  pero con más pasos. El firmware no es un editor.
- **Fuentes del equipo original:** Equipboard, Premier Guitar (Rig Rundown),
  Guitar World, MusicRadar, Bonedo y Sound On Sound. Dan el equipo de la
  grabación, casi nunca valores de perillas.
- **Tablaturas:** Songsterr (con ritmo y modo de audio original sincronizado)
  y Ultimate Guitar (a menudo sin ritmo). Las transcripciones tienen
  derechos de sus autores: no se copian al repositorio.

## 3. Experimentos

Seis canciones armadas a mano, con prueba de oído contra la grabación. Los
valores completos quedan como primeras fichas de ejemplo de F0011.

| # | canción | qué se probó | resultado |
|---|---|---|---|
| 1 | Loser (Tame Impala) | fuzz + flanger + delay corto + reverb, ampli en Clean | funciona; con phaser y flanger juntos se tapaba el riff, así que quedó solo el flanger |
| 2 | Do I Wanna Know? (Arctic Monkeys) | overdrive suave + trémolo como efecto clave | funciona; el Rate del trémolo se ajusta de oído al pulso del riff |
| 3 | R U Mine? (Arctic Monkeys) | NYC Muff con Sustain alto + ampli en Drive | demasiado ruido al rozar las cuerdas; con el ampli en Clean, Sustain 70 y un ZNR se resolvió |
| 4 | Master of Puppets (Metallica) | Comp + HG THRTTL con MdCut alto + ZNR | funciona; dos drives apilados (DIST 1 + HG THRTTL) no aportaban, así que quedó uno |
| 5 | Delusions of Saviour (Slayer) | dos variantes: MS 800 con el ampli en Clean, o HG THRTTL con el ampli en Drive | las dos sirven; el ZNR tenía que ir después de la ganancia y con Detect en GTRIN |
| 6 | Call Me Little Sunshine (Ghost) | dos patches (intro limpia y riff) con el mismo ampli | el Chorus no cabía en memoria; se reemplazó por TapeEcho o se liberó espacio |

## 4. Conclusión y recomendación

**Respuesta (confianza media-alta, basada en 6 canciones de estilos distintos):**
el proceso es repetible si cada canción se guarda con estos datos, y si se
revisan siempre las mismas reglas de armado.

### 4.1 Datos mínimos de una ficha

1. Afinación por cuerda (las tabs no siempre coinciden: se confirma de oído)
   y tempo, con sus cambios.
2. Pastilla recomendada por sección.
3. Ampli real: canal y cada perilla.
4. Uno o más patches (por sección o como variantes A/B): número de memoria,
   nombre y cadena de bloques en orden con todos sus parámetros.
5. Ajustes finos del tipo "si suena X, mover Y".
6. Fuentes (enlaces), nunca audio, letras ni tablaturas copiadas.

### 4.2 Reglas de armado (candidatas a validación automática en F0011)

| regla | descripción | origen |
|---|---|---|
| L-01 | Con un simulador de ampli en el patch (MS 800), el ampli real va en Clean: dos etapas de distorsión de ampli suenan embarradas | Slayer, Ghost |
| L-02 | El ZNR va después de la última etapa de ganancia y antes de delay y reverb | Master of Puppets, Slayer |
| L-03 | No usar dos bloques de modulación a la vez | Loser |
| L-04 | ZNR con Detect en GTRIN (EFXIN reacciona al ruido de la distorsión) | Slayer, Ghost |
| L-05 | Máximo 5 bloques por patch (límite del G1X Four) y memoria finita: un efecto no instalado puede no caber | Ghost |
| L-06 | Delay que sigue el tempo: negra = 60000/BPM ms, corchea = 30000/BPM ms | Ghost |

### 4.3 Hallazgos sobre parámetros (alimentan F0002)

- **Comp · Attack:** Slow deja pasar el golpe de la púa y Fast lo aprieta.
  Una sugerencia inicial al revés se corrigió.
- **HG THRTTL · MdCut:** más alto = medios más cavados (65-70 para Metallica,
  35-40 para Slayer). Una sugerencia de "subir MdCut para que suene menos
  cavado" estaba al revés.
- **TS Drive como empujón:** Gain muy bajo (~10) y Volume alto (~70). Con Gain
  alto suena nasal.
- **FD Spring · Lo/Hi:** en 100 retumba y suena áspero; el punto de partida es 60/70.
- **NYC Muff · Balance:** 100 = fuzz completo; más bajo mezcla señal limpia.

Bloques y parámetros relevados con ToneLib Zoom (nombres, sin rangos
confirmados; los rangos se completan en F0002 con el firmware):

| bloque | categoría en ToneLib | parámetros |
|---|---|---|
| Comp | Dynamics | Sense, Attack (Slow/Fast), Tone, Volume |
| ZNR | Dynamics | Detect (GTRIN/EFXIN), Depth, Threshold, Decay |
| NYC Muff | Overdrive / Distortion | Sustain, Tone, Balance, Volume |
| Zen O.DRV | Overdrive / Distortion | Gain, Tone, Voice, Volume |
| TS Drive | Overdrive / Distortion | Gain, Boost (Off/On), Tone, Volume |
| HG THRTTL | Overdrive / Distortion | Gain, Tone, MdCut, Volume |
| MS 800 | Amp simulator | Input (LO/HI), Bass, Middle, Treble, Presence, Gain, Volume |
| Chorus | Modulation | Depth, Rate, Tone, Mix |
| VinFLNGR | Modulation | PreD, Depth, Rate, Resonance |
| Phaser | Modulation | Color, Depth, Rate, Resonance |
| Tremolo | Modulation | Wave, Depth, Rate, Volume |
| TapeEcho | Delay | Time, F.B., Mix, Tail (Off/On) |
| AnalogDly | Delay | Time, F.B., Mix, Tail (Off/On) |
| Spring | Reverb | PreD, Decay, Mix, Tail (Off/On) |
| FD Spring | Reverb | Color (0/1), Lo, Hi, Mix |
| Room | Reverb | PreD, Decay, Mix, Tail (Off/On) |

### 4.4 Para practicar la parte (alimenta F0012)

Lo que más costó fue el ritmo, no el tono: leer las barras de corcheas y
semicorcheas, el palm mute parcial (solo bajo la línea P. M.), el conteo
"1 e y a" y el picado alterno con golpes en el aire. Un visor con la tab, un
cursor sincronizado con un metrónomo, repetición por compás o sección y
navegación nota a nota resolvió esas dudas mejor que las explicaciones en
texto.

**Siguiente paso:** crear F0011 y F0012. Volcar la tabla de 4.3 al catálogo
cuando se implemente F0002.

## 5. Riesgos detectados

- **Valores de oído:** dependen de la guitarra, las pastillas y el ampli de
  quien toca. Una ficha es un punto de partida, no una verdad; la comparación
  de tonematch (F0009) sirve para afinarla.
- **Errores de criterio que se cuelan:** dos sugerencias de parámetros estaban
  al revés (Attack del Comp y MdCut). Las reglas tienen que quedar escritas y
  probadas, no solo recordadas.
- **Transcripciones con derechos:** las tabs y sus ritmos no pueden vivir en
  el repositorio. El practicador tiene que cargarlas desde la PC del usuario.
- **Memoria del pedal:** una ficha puede pedir un efecto que no cabe en el
  pedal de otra persona.
