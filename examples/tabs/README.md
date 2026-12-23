# Practice tabs

The "Practicar" view of `tonematch serve` opens tabs in this format (F0012). Keep your own
tabs on your computer, for example in `~/.tonematch/tabs/`.

**Only made-up riffs go in this folder.** Transcriptions of real songs are copyrighted: do
not add them to the repository.

| file | what it shows |
|---|---|
| [`riff-de-ejemplo.json`](riff-de-ejemplo.json) | palm mute, gallop, ties, two guitars, sections and a slower 2/4 measure |
| [`tecnicas.json`](tecnicas.json) | drop D, 3/4, chords, grace note, slides, slurs, vibrato and muted strings |
| [`invalid/`](invalid) | tabs with mistakes and, in `expected.json`, the errors that Python and the browser must report |

## Write a tab

Start from a copy of `tecnicas.json`, and check it as you go:

```bash
tonematch tab validate my-tab.json
```

Each error names the field, counting from 0: `measures[3].notes[2].slot` is the third note
of the fourth measure.

### Time

A measure is a grid of sixteenth notes, called slots. A 4/4 measure has slots 0 to 15, a
3/4 measure 0 to 11 and a 2/4 measure 0 to 7.

| beat | slots | count |
|---|---|---|
| 1 | 0 1 2 3 | 1 e y a |
| 2 | 4 5 6 7 | 2 e y a |
| 3 | 8 9 10 11 | 3 e y a |
| 4 | 12 13 14 15 | 4 e y a |

### From standard tab notation

| on the page | here |
|---|---|
| quarter notes | one note every 4 slots: 0, 4, 8, 12 |
| one beam (eighth notes) | every 2 slots: 0, 2, 4, 6… |
| two beams (sixteenth notes) | every slot: 0, 1, 2, 3… |
| gallop (one eighth and two sixteenths) | slots 0, 2 and 3 of the beat |
| P. M. with a dashed line | `"mute": true` on each note |
| number in parentheses, or a tie | `"tie": true`: it keeps ringing and does not sound again |
| small number before a note | `"grace": "7"` |
| slide into a note, or out of it | `"slide": "in"`, `"out_down"` or `"out_up"` |
| slur (hammer-on or pull-off) | `"legato_next": true` on the first note |
| wavy line | `"vibrato": true` |
| ♩ = 68 | `"bpm": 68` on that measure; it lasts until the next change |

Triplets and thirty-second notes do not fit in this version of the format.

### Notes

`"frets": [[5, "3"], [6, "1"]]` is fret 3 on the 5th string and fret 1 on the 6th, played
together. The 1st string is the thinnest and the 6th the thickest. The fret is always text,
and `"x"` is a muted string. `"hint"` adds a reminder to the status bar.

`tuning` goes from the 6th string to the 1st: `["D", "A", "D", "G", "B", "E"]` is drop D.

### Sections and guitars

`sections` split the song from the first measure to the last, without gaps. `tracks` in a
section says which guitars play and which one is shown first. Without `sections`, the whole
tab is one.

All the fields are in the
[format table](../../docs/features/F0012-practicador-de-tablaturas.md#8-contracts-and-data).
