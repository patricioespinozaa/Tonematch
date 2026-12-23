# Design

## Context

The motivation is in `proposal.md` and the requirements in `specs/`. The Subir view (F0007) is HTML, CSS and
JS without a build. The server keeps no audio, so before comparing the files exist only in the browser.

## Goals / Non-Goals

**Goals:**

- Choose the passage by ear and by eye, without another program.
- Switch sides without losing the place in the passage.

**Non-Goals:**

- New endpoints, server-side waveforms or automatic alignment.

## Architecture

```
Subir view ── files ──▶ listen.js ──▶ range.js    pure functions: peaks, edges, positions, levels
   ▲                      │  │
   │ ranges               │  └──────▶ player.js   Web Audio: one source at a time, loop, switch
   └──────────────────────┘
"Comparar" ──▶ web/server.py: ref_segments ──▶ service.run_comparison(reference_segments=…)
```

| file | responsibility | must not |
|---|---|---|
| `web/static/js/range.js` | arithmetic of ranges, positions, peaks and playback level; no DOM and no audio | touch the page |
| `web/static/js/player.js` | play a range of one of two tracks and switch between them | know about files or the DOM |
| `web/static/js/listen.js` | the card: decode, draw, select and keep the range of each file | send requests |
| `web/server.py` | parse and validate `ref_segments` | analyze |
| `service.py` | apply one range to each reference | know about HTTP |

- **Decoding:** `OfflineAudioContext.decodeAudioData`, once per file. It needs no user gesture. The
  `AudioContext` is created on the first play.
- **Range of a file:** kept by `File` object, so removing a reference does not shift the ranges of the others.
  A new take starts without a range; the references keep theirs.
- **Switching:** the position is measured from the start of the range. The new side starts at that same
  distance, or at 0 if its range is shorter. A 15 ms fade avoids clicks.
- **Pointer:** pressing within 22 px of an edge moves it; dragging elsewhere creates a range; a click moves
  the playback position without starting it. `touch-action: pan-y` keeps vertical scrolling.

`CLAUDE.md` rule 2 still holds: peaks and playback level only serve to draw and to listen. They are not
shown as results or sent to the server.

## Contracts and Data

`POST /api/compare` gets one optional multipart field. No other contract changes.

| field | format | errors (400) |
|---|---|---|
| `ref_segments` | JSON: one `[start, end]` pair for each `reference`, in the same order, in seconds; `null` means the start or the end of the file. Example: `[[30.5, 42], [null, null]]` | "Los tramos de las referencias no son válidos." · "\<file\>: El fin del fragmento debe ser mayor que el inicio." |

- `ref_segments` takes priority over `ref_start` and `ref_end`, which still apply to every reference.
- `service.run_comparison` gets `reference_segments: list[Segment] | None`, with the same priority.
- The JSON report, `localStorage` and the CLI do not change.

## User Experience

Card "Escucha y elige el tramo", below the two upload cards. At 1280 px and at 390 px both waveforms are
stacked, so the same passage can be compared by eye.

- **Components:** `Card`, `Transport` (with a quiet play button, because the main action of the view is still
  "Comparar"), `Segmented` for the side, `Field` for the seconds, `Button` ghost for "Usar todo", and a new
  component, `Waveform`, added to the design system.
- **Color:** blue for your recording and amber for the reference. The name of the side is always next to it.

| state | what is shown |
|---|---|
| no files | the card is hidden |
| one file | its waveform; the other side of the switch is disabled |
| reading | "Leyendo el audio…" in place of the waveform |
| ready | waveform, edges, seconds fields |
| playing | pause icon, playback line and time |
| the browser cannot read it | "Tu navegador no puede leer este archivo. Puedes escribir los segundos y comparar igual." |

- **Accessibility:** each edge is a `slider` with its time as text. Arrows move 0.1 s, Shift with arrows 1 s,
  Home and End go to the limits.

## Decisions

| # | decision | discarded alternative | why |
|---|---|---|---|
| 1 | Decode and draw in the browser | peaks computed by a new endpoint | the audio is already there; no second upload |
| 2 | One range per reference | one shared range | the passage starts at a different second in each cover |
| 3 | JSON field `ref_segments` | repeat `ref_start` for each file | empty values and the order are explicit |
| 4 | One source at a time, switched by relative position | both playing at once with one muted | ranges can have different lengths, and two loops would drift apart |
| 5 | Match the volume by default | leave the levels as they are | the louder side tends to sound better, which hides the tone difference |
| 6 | SVG waveform with labels in HTML | canvas | it scales without redrawing and takes its colors from the tokens |

## Audio and Heuristics

N/A for the analysis: `analysis/` and `recommend/` do not change. `tonematch evaluate` must give the same result.

## Security, Rights and Gear

- The audio stays in the browser until "Comparar", as before. Nothing is stored.
- File names are shown with `textContent`. The new files are added to the static allowlist.
- `ref_segments` is untrusted input: its shape, count and values are validated.
- **Pedal:** N/A.

## Risks / Trade-offs

| risk | impact | mitigation |
|---|---|---|
| A whole song takes about 100 MB of memory once decoded | medium | only your recording and the references you open are decoded, and they are released when removed |
| MP3 decoders differ by a few hundredths of a second between the browser and the server | low | the range is rounded to 0.1 s |
| Some browsers do not decode OGG or FLAC | low | the seconds can still be typed |
| In a whole song, 1 px is about 1 s on a phone | medium | arrows and fields give 0.1 s; zoom stays in the backlog |
