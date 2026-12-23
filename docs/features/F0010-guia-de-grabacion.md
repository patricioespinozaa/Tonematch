# Recording guide for F0010

You are going to record 18 takes of about 35 seconds. Each one changes **a single thing** in
the patch, so we can check whether tonematch finds it. If you are short of time, record only
block 1: it is already useful.

The file names and the CSV columns are in Spanish. Keep them as they are.

## 1. Connection

- Cable from the pedal's OUTPUT to the input of an audio interface. The G1X Four's USB works
  for the editor and MIDI; the manual does not describe it as an audio output.
- The real amplifier is not involved. Do not record with a microphone.
- Record in WAV, 44.1 or 48 kHz. No normalizing, no noise reduction and no effects from the
  recording software.

## 2. Base patch

A new patch with **a single block: MS 800**.

| Gain | Bass | Middle | Treble | Presence |
|---|---|---|---|---|
| 40 | 50 | 50 | 50 | 50 |

- No ZNR, no compressor, no delay and no reverb.
- If you use another amp simulator, or a knob does not go from 0 to 100, note it.
- Same guitar, same pickup (bridge), volume and tone at 10, same pick.
- Do not move the expression pedal during the session.

## 3. Level

1. Set Gain to 90 and play hard.
2. Adjust the interface input so the peaks stay between −12 and −6 dBFS.
3. Go back to Gain 40 and **do not touch** that setting again.

If a take reaches 0 dBFS, it is useless: clipping gets confused with more Gain. Lower the
MS 800's Volume, repeat the take and note it. Overall volume does not affect the comparison;
clipping does.

## 4. What to play

Metronome at **100 BPM in headphones**, from your phone. Do not use the pedal's rhythms: they
come out of the same output and would be recorded.

| pattern | what you play | what for |
|---|---|---|
| `riff` | continuous eighth notes on the 6th, 5th and 4th strings, no palm mute | knobs and Gain |
| `corto` (short) | one note per beat, muted right away with your hand, leaving silence | compressor, reverb, delay |
| `largo` (long) | one power chord every 4 beats, letting it ring | tremolo, chorus |

- Make up a simple riff and **always play the same one**, in the same position.
- Play for at least 30 seconds straight. A Bass change is not always detected with 12.
- Play each take again. Do not copy or edit a previous take.

## 5. The takes

Before each take, go back to the base patch and make only the change listed.

**Block 1: knobs (7 takes, the most important)**

| file | change |
|---|---|
| `riff_base_1.wav` | none |
| `riff_middle_90.wav` | Middle 50 → 90 |
| `riff_bass_10.wav` | Bass 50 → 10 |
| `riff_treble_90.wav` | Treble 50 → 90 |
| `riff_presence_10.wav` | Presence 50 → 10 |
| `riff_gain_90.wav` | Gain 40 → 90 |
| `riff_base_2.wav` | none, at the end |

**Block 2: short notes (5 takes)**

| file | change |
|---|---|
| `corto_base_1.wav` | none |
| `corto_comp_on.wav` | add Comp, with high Sense |
| `corto_reverb_on.wav` | add Room, with high Decay and Mix |
| `corto_delay_375.wav` | add TapeEcho: Time 375 ms, F.B. and Mix near the middle |
| `corto_base_2.wav` | none, at the end |

**Block 3: long notes (4 takes)**

| file | change |
|---|---|
| `largo_base_1.wav` | none |
| `largo_tremolo_on.wav` | add Tremolo, with high Depth |
| `largo_chorus_on.wav` | add Chorus, with high Depth and Mix (optional if it does not fit in memory) |
| `largo_base_2.wav` | none, at the end |

**Block 4: known limits (2 takes)**

tonematch is expected to fail here. These takes tell us whether it also happens with real
audio, and they do not count as errors.

| file | change |
|---|---|
| `riff_delay_375.wav` | the same TapeEcho, with the legato riff |
| `corto_delay-reverb_on.wav` | TapeEcho and Room together, with short notes |

The third limit, Bass with 12 seconds, needs no extra take: the ones in block 1 are trimmed.

## 6. How to take notes

Copy [`F0010-tomas.csv`](F0010-tomas.csv). It already has one row per take. Just:

- correct `valor_base` (base value) and `valor_toma` (take value) if you used other numbers;
- in `notas` (notes), write the effect's parameters (for example `Room Decay 80 Mix 50`) and
  anything odd: a playing mistake, a dropout, a Volume adjustment;
- delete the rows you did not record.

Add in a message the guitar, the pickup, the interface and the pedal's firmware.

## 7. Delivery

Share the WAV files and the CSV in the project thread. Do not upload them to the repository.
If you want to see a result first:

```bash
tonematch compare --mine riff_base_1.wav --reference riff_middle_90.wav --no-calibration
```

It should suggest raising Middle ("Subir Middle").
