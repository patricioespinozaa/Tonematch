# Design

## Context

The motivation is in `proposal.md` and the requirements in `specs/`. The F0007 interface is HTML,
CSS and JS without a build, served from an allowlist on `127.0.0.1`.

## Goals / Non-Goals

**Goals:**

- Sound and cursor without drift, with the Web Audio clock.
- The same validation rules in Python and in the browser.

**Non-Goals:**

- Evaluating what the musician plays or using the original recording.
- New endpoints: the tab never reaches the server.

## Architecture

```
browser
  index.html  #practicar
  practice/view.js ── file.js: File ──▶ JSON ──▶ schema.js (same rules as Python)
        │                                         │
        │                              errors → error card
        ▼
  song.js: measures, sections, next position and seconds of each sixteenth note
        │
        ├─ sheet.js: draws the visible section
        └─ player.js (Web Audio): schedules clicks and tones ~120 ms ahead every 25 ms;
           requestAnimationFrame reads the queue and moves the cursor by AudioContext.currentTime

python
  tabs/schema.py  validate_tab(data) → errors with a path
  tabs/files.py   read_tab(path) → data
  cli.py tab validate ── service.validate_tab_file()
```

- **Timeline:** each measure has `len` sixteenth notes (16 in 4/4, 8 in 2/4, 12 in 3/4). The time of
  each one is `60 / (control × measure_bpm / base_bpm) / 4`.
- **Clock:** sound is scheduled with `AudioContext.currentTime`, not with `setTimeout`, so it does not
  drift. The drawing only reads which event has already sounded.
- **One section at a time:** the current section is drawn. In "whole song", the view changes by itself
  when moving to the next section.
- **Server:** it only serves the modules in `practice/` and one example tab, added to `STATIC_FILES`. There
  is no new endpoint.
- **Double validation:** Python (`tabs/schema.py`, with tests) and JS (in the browser, to give errors
  without a server). Both follow the table in "Data formats". A Python test compares the messages with
  a shared list in `examples/tabs/invalid/`.

## Contracts and Data

### Interface

| command or function | input | output | errors | consumer |
|---|---|---|---|---|
| `tonematch tab validate <path>… [--json]` | tab files | errors per field | 1: there are errors | musician, CI |
| `service.validate_tab(data) -> list[TabError]` | JSON data | errors | — | other features |
| `service.validate_tab_file(path) -> list[TabError]` | file | errors | a file that cannot be read is one error without a path | CLI |
| `#practicar` view | file chosen in the browser | drawing and playback | error card | musician |

No changes to the JSON report or to `POST /api/compare`.

### Data formats

| structure | change | version | compatibility |
|---|---|---|---|
| Practice tab | new | `tab_version` "1.0" | — |
| The server's `STATIC_FILES` | adds `js/practice/*.js` and `examples/riff-de-ejemplo.json` | — | — |

Example with a **made-up** riff:

```json
{
  "tab_version": "1.0",
  "title": "Riff de ejemplo",
  "artist": "tonematch",
  "tuning": ["E", "A", "D", "G", "B", "E"],
  "base_bpm": 90,
  "tracks": [
    { "id": "g1", "name": "Guitarra 1" },
    { "id": "g2", "name": "Guitarra 2" }
  ],
  "sections": [
    { "name": "Intro", "from": 1, "to": 2, "tracks": ["g2", "g1"] },
    { "name": "Riff", "from": 3, "to": 4 }
  ],
  "measures": [
    {
      "number": 3,
      "time": "4/4",
      "bpm": 90,
      "notes": [
        { "track": "g1", "slot": 0, "frets": [[5, "3"], [6, "1"]], "mute": true },
        { "track": "g1", "slot": 2, "frets": [[5, "3"], [6, "1"]], "mute": true },
        { "track": "g1", "slot": 12, "frets": [[5, "5"], [6, "3"]], "legato_next": true },
        { "track": "g1", "slot": 13, "frets": [[5, "3"], [6, "1"]] }
      ]
    }
  ]
}
```

| field | type | required | notes |
|---|---|---|---|
| `tuning` | 6 texts | yes | from the 6th to the 1st (same as F0011) |
| `base_bpm` | number | yes | reference tempo of the tab |
| `tracks[]` | `{id, name}` | yes | at least one track |
| `sections[]` | `{name, from, to, tracks?}` | no | without sections, the whole tab is one; they follow each other from measure 1 to the last; `tracks` orders the selector (the first is the initial one) |
| `measures[].number` | integer | yes | consecutive from 1 |
| `measures[].time` | `4/4` · `3/4` · `2/4` | no | 4/4 by default |
| `measures[].bpm` | number | no | by default, that of the previous measure |
| `measures[].notes` | list | no | without it, the measure is silent |
| `notes[].track` | track id | yes | |
| `notes[].slot` | integer | yes | sixteenth note within the measure: 0 to 4·beats−1 |
| `notes[].frets` | list `[string, fret]` | yes | string 1 = the thinnest, 6 = the thickest; fret as text (`"13"`, `"x"`) |
| `notes[].mute` | boolean | no | palm mute |
| `notes[].tie` | boolean | no | keeps ringing: drawn in parentheses and does not sound |
| `notes[].grace` | text | no | grace note before the main one |
| `notes[].slide` | `in` · `out_down` · `out_up` | no | `13↘` = `out_down` |
| `notes[].legato_next` | boolean | no | slur to the next note |
| `notes[].vibrato` | boolean | no | |
| `notes[].hint` | text | no | what to do, for the status bar |

### Inputs and outputs

| input or output | location | format | volume |
|---|---|---|---|
| User's tab | their computer (for example `~/.tonematch/tabs/`), read by the browser | JSON | < 100 KB |
| Example tabs | `examples/tabs/` (synthetic) | JSON | 2 valid and several invalid |
| Preferences (checkboxes, repetition, and the tempo with the title of its tab) | `localStorage` (`tonematch.practice.v1`) | JSON | < 1 KB |

## User Experience

- **Screen:** "Practicar" tab next to Subir, Informe and Iteraciones. At the top, section buttons; then
  playback controls, tempo, sounds and track selector; a status bar ("Estrofa 1 · compás 10 · tiempo 2 ·
  di «y» · 2/0 con palm mute"); below, the tab.
- **States:** no tab (invitation to load a file and a link to the format) · invalid tab (card with the
  first 5 errors) · ready · playing · count-in ("Prepárate: 3") · end.
- **Colors with meaning:** violet = palm mute, orange = open, gray = tied. In addition to the color,
  "P.M." with a dashed line and parentheses (R-04).
- **Transcription guide:** the README in `examples/tabs/` explains how to move a tab from Songsterr to
  this format by hand: one beat = slots 0-3, 4-7, 8-11 and 12-15; two beams = sixteenth notes; gallop =
  slots 0, 2 and 3; P. M. = `mute`; small numbers = `grace`; `♩ = N` = `bpm`.

## Decisions

| # | decision | discarded alternative | why | who / when |
|---|---|---|---|---|
| 1 | The tab is read in the browser and not uploaded | upload endpoint | privacy and rights: the transcription does not go through the server | author, 2026-12-23 |
| 2 | Own JSON format | Guitar Pro or MusicXML | no dependencies, easy to write by hand and validate; importing stays in the backlog | author, 2026-12-23 |
| 3 | Sixteenth-note grid | free durations (triplets, thirty-second notes) | covers the R0002 cases; triplets are added in another version of the format | author, 2026-12-23 |
| 4 | Web Audio with oscillators, no samples | sampled guitar sound | no audio files in the repo and no network | author, 2026-12-23 |
| 5 | The new view lives in `web/static/` | separate application | reuses `tonematch serve`; rule 2 still holds: the web does not compute audio measurements | author, 2026-12-23 |
| 6 | Notes as HTML buttons (TabMeasure in the design system) | SVG, canvas | the approved design uses them, and the keyboard and screen readers reach each note | implementation, 2026-12-23 |
| 7 | No triplets in version 1.0 | include them now | no R0002 song needs them | author, 2026-12-23 |
| 8 | The last position is not saved | save it per tab | `localStorage` stores only preferences; it can be added without changing the format | author, 2026-12-23 |
| 9 | One measure per row at 390 px and two on wide screens | always two | the notes would be too close together to tap | author, 2026-12-23 |
| 10 | Sections cover every measure, in order | allow gaps | a measure outside every section could not be reached in the view | implementation, 2026-12-23 |
| 11 | The tab gives no octave: each string is at most 3 semitones above the standard tuning, else below it | ask for the octave | same `tuning` as F0011; covers the usual drop and lowered tunings | implementation, 2026-12-23 |
| 12 | On a phone the status bar stays in view and has its own play button | the controls only at the top | the controls scroll away while the tab plays | implementation, 2026-12-23 |
| 13 | Space plays or pauses even with the focus on a button; Enter presses it | let space press the button | after clicking a note, space would go back to it instead of pausing | implementation, 2026-12-23 |

`CLAUDE.md` rule 2 says that the interface "only shows the report". The practice view does not compute
audio measurements, but it adds a new responsibility to `web/static/`: that rule and
`docs/architecture.md` are updated in the same PR. An ADR is not needed because the layering principle
does not change.

## Audio and Heuristics

N/A: there is no audio analysis or models. The metronome is an oscillator.

## Security, Rights and Gear

- **Copyright:** transcriptions of real songs are not uploaded to the repository (R-15). Examples and
  tests use made-up riffs.
- **External services:** none. The tab does not leave the browser.
- **Untrusted input:** the tab file is treated as untrusted: texts with `textContent`, maximum size of
  1 MB and validation before drawing.
- **Pedal:** N/A.

## Risks / Trade-offs

| risk | impact | mitigation |
|---|---|---|
| Transcribing by hand is slow | medium | transcription guide; importing from Guitar Pro in the backlog |
| Rhythm mistakes when transcribing | medium | the player lets you hear them; the validator checks slots outside the measure |
| Browsers block audio until a gesture | low | the audio context is created when pressing "Tocar" |
| Drift on slow phones | low | sound is scheduled with the audio clock; the drawing can lag without affecting the rhythm |
| Divergence between the Python and JS validators | medium | shared invalid cases in `examples/tabs/invalid/` |

**Dependencies:** F0007 (server and views). It does not depend on F0011, but the sheet will be able to
link its tab.
