# tonematch

Compara el sonido de tu guitarra con el de una canción y te dice qué perillas
mover en tu pedalera para acercarte. Pensado para la **Zoom G1X Four**, pero el
análisis sirve para cualquier equipo.

> Estado: v0.1, experimental. El análisis funciona; los umbrales todavía se
> están calibrando con grabaciones reales (ver
> [F0001](docs/features/F0001-comparacion-offline.md)).

## Cómo funciona

1. **Consigue la referencia:** la guitarra aislada de la canción (con
   [Moises](https://moises.ai) o [Demucs](https://github.com/adefossez/demucs))
   o un cover donde la guitarra se escuche sola.
2. **Grábate** tocando el mismo fragmento con tu patch actual.
3. **Compara:**

   ```bash
   tonematch compare --mine mi_toma.wav --reference original_guitarra.wav cover1.wav \
       --start 12 --end 40 --ref-start 61 --ref-end 89
   ```

4. **Aplica** uno o dos cambios en ToneLib-Zoom o en el pedal, vuelve a grabar
   y compara otra vez.

Ejemplo de salida:

```
## Cambios sugeridos

1. Subir Gain ~20 puntos. La referencia suena más saturada (planitud x2.40).
   Ajusta esto primero y vuelve a comparar antes de tocar la ecualización.
2. Subir Middle ~30 puntos. La referencia tiene 4.6 dB más en la banda 'mid'.
3. Bajar Bass ~20 puntos. La referencia tiene 2.9 dB menos en la banda 'low'.
```

## Instalación

Requiere Python 3.10 o superior.

```bash
git clone <url-del-repo> tonematch
cd tonematch
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

## Consejos para grabar

- **Graba por línea**, no con el micrófono del celular frente al parlante: la
  sala y el parlante cambian mucho el resultado. Salida de auriculares del
  pedal → entrada de una interfaz de audio, o la salida USB de audio si tu
  configuración la permite.
- **Usa acordes o riffs**, no notas sueltas: la medida de saturación es más
  fiable con varias notas a la vez.
- **Recorta el mismo pasaje** en ambos archivos (`--start/--end` y
  `--ref-start/--ref-end`).
- **Varias referencias** (original + covers) se promedian y reducen el efecto
  de restos de otros instrumentos.

## Qué mide

| medida | qué indica | controles relacionados |
|---|---|---|
| Energía en 5 bandas (80 Hz–10 kHz) | balance graves/medios/agudos | Bass, Middle, Treble, Presence |
| Centroide espectral | brillo general | Treble, Presence, tono de la guitarra |
| Planitud espectral | cantidad de saturación | Gain, pedales de drive |
| Factor de cresta | compresión y dinámica | Compresor, Gain |

## Limitaciones

- No clona un sonido: la mezcla, el doblado de guitarras y la masterización
  del disco no se reproducen con un pedal. El objetivo es acercarse.
- Tu guitarra y tus pastillas importan tanto como el patch.
- Todavía no detecta reverb, delay ni modulación.
- Los "puntos de perilla" son orientativos hasta tener el catálogo del pedal.

## Hoja de ruta

Catálogo del G1X Four, separación automática con Demucs, recomendaciones con
LLM, escritura al pedal por MIDI y modo en vivo. Detalle en
[`docs/README.md`](docs/README.md).

## Contribuir

Lee [`CLAUDE.md`](CLAUDE.md) (reglas del proyecto) y
[`docs/README.md`](docs/README.md) (cómo documentar features, fixes,
auditorías y decisiones). Nunca subas audio con derechos de autor al
repositorio.

## Aviso

No está afiliado a Zoom Corporation ni a ToneLib. "Zoom", "G1X Four" y
"ToneLib" son marcas de sus respectivos dueños.

## Licencia

MIT. Ver [`LICENSE`](LICENSE).
