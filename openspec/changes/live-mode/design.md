# Design

## Context

The comparison takes about one second for 20 s of audio, so the same analysis can run again and
again while the user plays. The requirements are in `specs/`.

## Goals / Non-Goals

**Goals:** a short loop between moving a knob and seeing the result, with the same measurements
as the report.

**Non-Goals:** a second, faster analysis. Two algorithms would give two answers.

## Architecture

```
input ─▶ live-worklet.js ─▶ live.js (last 20 s) ──PCM──▶ web/live.py ─▶ service.compare_live
                               ▲                                              │
                               └── signal, peak, clipped, report (JSON) ◀─────┘
```

- `service.load_target` analyzes the references once. `run_comparison` uses it too.
- `service.compare_live` decides if there is enough guitar and compares.
- `web/live.py` keeps the open sessions in memory: measurements, never audio.
- `js/target.js` gathers what was chosen in the upload view, for both views.

## Contracts and Data

| endpoint | input | output | errors |
|---|---|---|---|
| `POST /api/live/start` | the reference fields of `/api/compare` | `{session, window_s, needed_s}` | 400, 403 |
| `POST /api/live/update?session=…&rate=…` | mono PCM, 16 bits, little endian | `{signal_s, peak_db, clipped, report}`; `report` is null until there is enough guitar | 400, 403, 404, 413 |

`report` is the usual JSON report, with `sources.mine` = "En vivo". Its version does not change.

## Audio and Heuristics

| constant | value | why |
|---|---|---|
| window | 20 s | a comparison takes about 1 s, half of the time between updates |
| guitar needed | 8 s | see the table |
| no signal | peak below −50 dB in the last 2 s | above the noise of an interface, below a soft take |
| what was played | from the first note to 3 s after the last one, or while it sounds within 12 dB of the notes | hum has no notes; with a lot of gain few notes stand out, but the level stays |

Synthetic riffs compared with another take of the same riff, 8 pairs per row and gain setting:

| seconds | false suggestions, same gear | +6 dB in Middle found | mean distance, same gear |
|---|---|---|---|
| 6 (with gain) | 0/8 | 8/8 | 0.75 dB |
| 8 | 0/16 | 16/16 | 0.64 dB |
| 20 | 0/16 | 16/16 | 0.52 dB |

The distance never reaches 0 and moves by some tenths between takes, so the view warns that less
than 1 dB may come from the playing.

The browser is asked not to cancel echo, reduce noise or control the gain: those filters are made
for voice and change the tone of a guitar.

## User Experience

| state | what is shown |
|---|---|
| no references | card that leads to the upload view |
| ready | references and "Empezar a escuchar"; what happens with the sound |
| starting | disabled button, "Preparando…" |
| listening | status, progress to 8 s, "Cambié una perilla" and "Dejar de escuchar"; the input, if there are several |
| with result | distance (and the previous one), up to two changes, difference per band, "Ver informe completo" |
| stopped | the last result stays |
| error | what failed and what to do |

Components of the ToneMatch design system: Card, Kpi, Chip, Field, Button (primary for the next
step, ghost for the rest) and the difference per band of the report, with its tokens. The upload
view gets a ghost button, "Tocar en vivo".

## Decisions

| # | decision | discarded alternative | why |
|---|---|---|---|
| 1 | Capture in the browser | `sounddevice` in Python | no new dependency, and the browser asks for permission and lists the inputs |
| 2 | Send the whole window each time | send only what is new | the server keeps no audio; 2 MB to the same computer is nothing |
| 3 | A button after each change | detect the change | a change of passage looks like a change of knob |
| 4 | Forget the patch values after the first change | ask what was moved | the view would give wrong values if the answer were wrong |
| 5 | Do not learn the calibration from live takes | mark each change | knobs move without a mark |
| 6 | Use the loudest channel of the input | average them | the average hides clipping and adds noise |
| 7 | Show two changes at most | show all | the report recommends one or two at a time |

## Risks / Trade-offs

- [Playing another passage gives other suggestions] → the view asks for the same passage, and the
  comparison already warns about another register.
- [Not tried with a real interface] → checked with a simulated input; the musician has to confirm it.
