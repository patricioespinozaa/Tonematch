# ADR-0001 — Comparar archivos de audio antes que audio en vivo

| campo | valor |
|---|---|
| **Estado** | `aceptado` |
| **Fecha** | 2026-10-30 |
| **Autor** | p.bastian.2021@gmail.com |
| **Origen** | conversación inicial del proyecto, F0001 |

## Contexto

El objetivo es acercar el sonido de mi guitarra con la Zoom G1X Four al de una
canción. Se puede comparar en vivo (capturando la salida del pedal mientras
toco) o a partir de archivos grabados.

## Decisión

La primera versión trabaja solo con archivos: una grabación mía y una o más
referencias ya grabadas. El modo en vivo queda para más adelante, reutilizando
el mismo análisis.

## Alternativas consideradas

| alternativa | a favor | en contra |
|---|---|---|
| Archivos (elegida) | simple, reproducible, testeable, sin drivers de audio | ciclo más lento: grabar, guardar, comparar |
| En vivo | respuesta inmediata al girar perillas | latencia, drivers por sistema operativo, difícil de testear |

## Consecuencias

- **Positivas:** el núcleo (`analysis/`, `recommend/`) no depende de cómo llega
  el audio; el modo en vivo solo tendrá que entregar arrays de NumPy.
- **Negativas:** cada iteración requiere volver a grabar.
- **Qué actualizar:** nada más por ahora.
