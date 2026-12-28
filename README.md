# tonematch

Compares the sound of your guitar with the guitar in a song and tells you which
knobs to move on your pedal to get closer. It is built for the **Zoom G1X
Four**, but the analysis works for any gear.

> Status: v0.3, experimental. Validated with an evaluation with known answers
> (23/23 cases, no false positives; see
> [F0009](docs/features/F0009-analisis-v2.md)). It still has to be validated with
> real recordings.

The interface, the CLI messages and the report are in Spanish.

## How it works

1. **Get the reference:** the isolated guitar of the song (with
   [Moises](https://moises.ai) or [`tonematch separate`](#use-a-full-song)) or a
   cover where the guitar plays alone.
2. **Record yourself** playing the same passage with your current patch.
3. **Compare** from the browser:

   ```bash
   tonematch serve
   ```

   It opens `http://127.0.0.1:8765` with three views to compare, and one to [practice](#practice-a-tab):

   - **Subir** (upload): choose your recording and one or more references from
     your computer (or drag them in) and, if you want, the range to compare.
   - **Informe** (report): which knobs to move and in what order, the difference
     per band, your frequency profile next to the reference's, and how
     saturation, brightness and dynamics compare. You can download the report as
     JSON.
   - **Iteraciones** (iterations): how the difference shrinks take after take with
     the same references (stored in your browser).

4. **Apply** one or two changes in ToneLib-Zoom or on the pedal, record again and
   upload the new take.

Everything runs on your computer: the audio never leaves it and is deleted when
each analysis ends. The only command that uses the internet is the optional
[`tonematch advise`](#advice-from-an-llm-optional), and it does not send audio.

### Tell it what is in your patch

Write the blocks in order, with the values you know, in **Tu patch** (on the web)
or with `--patch`:

```bash
tonematch compare --mine my_take.wav --reference ref.wav \
    --patch "NYC Muff: Sustain=70, Tone=58 > ZNR > FD Spring: Mix=12"
```

Each change then names the block, the parameter and the new value, for example
`NYC Muff · Sustain: 70 → 90`. Both the pedal's names (SUSTN) and ToneLib's
(Sustain) work. To see the parameters and ranges of an effect:
`tonematch catalog "NYC Muff"`.

Zoom does not publish how many seconds Decay stands for or how many Hz Rate
stands for, so for those it suggests a trial step or leaves it to your ear.

### While you play

With a reference chosen, press **Tocar en vivo** (play live) and plug your guitar into
your audio interface. Do not play for the first two seconds, while it measures the noise
of your pedal. After 8 seconds of guitar you see the distance and what to move.
When you move a knob, press **Cambié una perilla** (I moved a knob) and play the passage
again: you will see whether you got closer. The sound is analyzed on your computer and is
not stored.

### From the terminal

```bash
tonematch compare --mine my_take.wav --reference original_guitar.wav cover1.wav \
    --start 12 --end 40 --ref-start 61 --ref-end 89 --json report.json
```

Sample output:

```
## Cambios sugeridos

1. Subir Gain ~20 puntos [confianza alta]. La referencia está más saturada: sus picos
   están 8,6 dB más recortados y sus notas sostienen más. Ajusta esto primero.
2. Subir Middle ~35 puntos [confianza baja]. Explica ~5,3 dB de menos en la zona de
   Middle (medios, 400 Hz–1,2 kHz). Revísalo después de ajustar el Gain.
3. Reverb (decay ≈ 1,9 s) [confianza media]. La cola entre notas de la referencia dura
   ~1,9 s y la tuya es seca.
```

It suggests raising Gain first, then Middle, and adding reverb, each with its
confidence and the measurement behind it.

### Use a full song

ToneMatch can take the guitar out of a song with
[Demucs](https://github.com/adefossez/demucs). It is an optional install, because it
brings PyTorch:

```bash
pip install -e ".[separate]"
tonematch compare --mine my_take.wav --mix song.mp3 --mix-start 61 --mix-end 89
```

To listen to the guitar first, or to upload it to the web interface as a reference:

```bash
tonematch separate song.mp3      # creates song-guitarra.wav
```

- The first run downloads the model. Without a graphics card, Demucs takes about 1.5
  times the length of the song.
- The song never leaves your computer. Its guitar is kept in
  `~/.tonematch/separated/`, so it is separated only once. Delete that folder
  whenever you want the space back.
- The separation is not perfect: traces of other instruments can remain, the guitar
  can lose low end, and two guitars come out together. Confirm the EQ changes by ear.
- Where other instruments are much louder than the guitar, almost always in the low
  end, ToneMatch asks for more evidence before suggesting a change. If it cannot judge
  Bass, the report says so: set it by ear or compare with an isolated guitar.
- Demucs' author says that the license of this model's weights is unclear and likely
  non-commercial. ToneMatch does not include them.

## Installation

Requires Python 3.10 or later.

```bash
git clone <repo-url> tonematch
cd tonematch
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
tonematch serve
```

On Windows, if `tonematch` is not recognized, use
`python -m tonematch.cli serve`. If port 8765 is taken:
`tonematch serve --port 8766`.

In the web interface you can listen to your recording and the reference before
comparing, switch between them while they sound, and drag on the waveform to
choose the passage. Each reference keeps its own range.

## Practice a tab

The **Practicar** view of `tonematch serve` plays a tablature with a metronome, a cursor
and the count for each note. Repeat a measure, a section or the whole song, and set the
tempo between 40 and 200 BPM. Space plays or pauses, the arrows change the note, and Shift
with the arrows changes the measure.

Under the tab, a fretboard lights up the strings and frets that sound and outlines the next
ones with a dashed ring. Uncheck "Mástil" to hide it.

Choose "Mástil 3D" or "Guitarra 3D" to see the same notes on a 3D model of an Ibanez GRX120SP. Drag
it sideways to turn it. It needs a browser with WebGL, and no connection.

Try it with the example riff, or write your own tab with the
[format guide](examples/tabs/README.md) and check it with:

```bash
tonematch tab validate my-tab.json
```

The browser reads the tab from your computer and never sends it to the server.

## Recording tips

- **Record direct**, not with your phone's microphone in front of the speaker: the
  room and the speaker change the result a lot. Use the pedal's headphone output
  into an audio interface, or the USB audio output if your setup allows it.
- **Use passages of 20 to 60 s.** Below ~15 s, the differences between takes in the
  low end are as large as a Bass change.
- **Play the same passage in the same octave** as the reference. Otherwise you will
  see a warning and the EQ suggestions become much more cautious.
- **Include a pause and a long note** if you want reverb, delay and modulation to be
  measured (in a legato riff they cannot be told apart from the rhythm).
- **Several references** (original + covers) are combined with the median: what they
  share counts; where they disagree, nothing is suggested.

## What it measures and how it decides

| measurement | how | used for |
|---|---|---|
| Spectral curve | 20 third-octave bands, median per frame, with its uncertainty | EQ |
| Saturation | peak clipping (crest factor), confirmed by sustain or inharmonicity | Gain |
| Dynamics | attack, sustain and level range per note | compressor |
| Reverb | decay of the tail between notes (estimated RT60) | reverb |
| Delay | repeats in the autocorrelation of the onsets | delay |
| Modulation | volume or pitch oscillation inside long notes | tremolo, chorus |

EQ is decided by **fitting** the curve with models of Bass, Middle, Treble and
Presence, knob by knob, and only what exceeds two standard errors of the
measurement is suggested. What no knob explains appears as **EQ gráfico**
(graphic EQ). The order is always Gain → compressor → EQ → effects.

## Advice from an LLM (optional)

The report gives separate suggestions. `tonematch advise` asks Claude, Anthropic's
LLM, to turn them into one ordered plan for the blocks in your pedal:

```bash
pip install -e ".[llm]"
tonematch compare --mine my_take.wav --reference ref.wav \
    --patch "NYC Muff: Sustain=70, Tone=58 > ZNR" --json report.json
tonematch advise report.json --dry-run                         # see what would be sent
tonematch advise report.json --song r-u-mine --dir examples/songs
```

It also reads the JSON that you download from the web interface. It needs to know
your patch: write it when you compare, or use the one in a song sheet with `--song`.

**What leaves your computer.** The measured differences and suggestions, your patch
and, with `--song`, the title, artist, tuning, tempo, technique notes, and the amp and
pedal settings of the sheet. Never the audio, the names of your files or your
calibration. Anthropic [keeps the
requests for 30 days](https://support.claude.com/en/articles/15425996-data-retention-practices-for-covered-models).

**Key and cost.** You need your own [Claude API key](https://platform.claude.com) in
the `ANTHROPIC_API_KEY` environment variable. Each plan is charged to that account,
and the tokens used appear at the end. Do not write the key in a file of the
repository.

**What is checked.** ToneMatch discards the steps that name a block, parameter or
value that your pedal does not have, or that go against what was measured, and tells
you which ones. It cannot check the explanations: trust your ear and compare again.

## Calibration: let it learn your gear

By default, 10 points of a knob are assumed to move 1.5 dB. Your gear may differ,
and there are two ways to measure it:

- **Automatic:** in the report, tick **Aplicado** (applied) on the knobs you move.
  When you upload the next take with the same references, tonematch measures how
  much the sound really changed and adjusts the scale.
- **Sweep:** record the same riff with one knob in several positions:

  ```bash
  tonematch calibrate --control middle --take mid30.wav=30 --take mid50.wav=50 \
      --take mid70.wav=70 --profile "MS 800"
  ```

It is stored in `~/.tonematch/calibration.json` (numbers only, never audio). Use
`--profile` to keep one calibration per amplifier.

## Song sheets: save how to sound like a song

A sheet is a JSON file with the tuning, the tempo, the knobs of your amp and the
pedal patch of a song, so you can repeat the setup later.

```bash
tonematch song new my-song        # creates ~/.tonematch/songs/my-song.json
tonematch song validate my-song   # finds errors and known assembly mistakes
tonematch song show my-song       # shows it, ready to copy to the pedal
tonematch song list
```

You can do the same in the web interface: open **Canciones** (songs) in `tonematch serve`.

To add a song:

1. Create the sheet and open the file in a text editor. In **Canciones**, write the title and
   the artist, and the text opens on the same page.
2. Fill in the tuning, the amp and the blocks, in signal order. `tonematch catalog
   "NYC Muff"` shows the parameters of a block.
3. Validate it. Errors say which field to fix. Warnings (`aviso`) do not block
   anything: they point out things that usually sound bad, such as an amp simulator
   into an amp on Drive. To silence one, add it to `lint_ignore` with your reason.

There are six finished sheets in [`examples/songs/`](examples/songs). To see one:

```bash
tonematch song show r-u-mine --dir examples/songs
```

### Compare from a sheet

With a sheet, tonematch already knows your patch and gives exact values:

```bash
tonematch compare --mine my_take.wav --reference original.wav --song my-song --json report.json
tonematch song apply my-song --report report.json --changes 1 3 --amp Bass=6
```

The second command saves to the sheet the changes 1 and 3 of the report, and the new
position of a knob of your amp. The previous sheet stays in `my-song.json.bak`. If the
song has several patches, choose one with `--song-patch`.

In the web interface, press **Comparar desde esta ficha** (compare from this sheet) in the
sheet, or choose the song in **Punto de partida** (starting point) when you upload. In the
report, tick **Aplicado** on what you changed and press **Guardar en la ficha** (save to
the sheet).

Use `--dir` or `TONEMATCH_SONGS_DIR` to keep your sheets in another folder. A sheet
does not accept lyrics, tablature or audio.

## Evaluation

```bash
tonematch evaluate
```

It generates synthetic takes with known changes (EQ, saturation, compressor,
reverb, delay, tremolo, chorus, another take, another octave, references that
disagree) and checks what the algorithm suggests. Current result: 23/23 cases, 0
false positives and a mean EQ error of 3.3 points (version 0.2 got 3/17, with 14
false positives and an error of 21 points).

## Limitations

- It does not clone a sound: the mix, doubled guitars and mastering of the record
  cannot be reproduced with a pedal. The goal is to get closer.
- Your guitar and pickups matter as much as the patch.
- Validated with synthetic audio; validation with real recordings is pending.
- A mastering limiter in the reference can look like "more saturation".
- Known limitations (measured in the evaluation): a 6 dB Bass change is not
  detected with 12 s takes (it is with 24 s); delay is not detected with legato
  notes or together with a long reverb; with a full song, a real Bass change is not
  detected if the bass covers the low end of the guitar.
- The knob shapes are generic, not those of each amp in the pedal; calibration
  corrects the scale, not the shape.

## Roadmap

Song separation in the web interface, writing to the pedal
over MIDI, live mode and evaluation with real recordings. Details in
[`docs/README.md`](docs/README.md).

## Contributing

Read [`docs/workflow.md`](docs/workflow.md) (the steps of each feature),
[`CLAUDE.md`](CLAUDE.md) (project rules) and [`docs/README.md`](docs/README.md) (how
to document features, fixes, audits and decisions). Never upload copyrighted audio
to the repository.

## Notice

Not affiliated with Zoom Corporation or ToneLib. "Zoom", "G1X Four" and "ToneLib"
are trademarks of their respective owners.

## License

MIT. See [`LICENSE`](LICENSE).
