# Architecture

## Principle

The analysis does not know where the audio comes from or what gear the suggestions are
for. Each layer hands simple data (arrays, dataclasses, JSON) to the next, so the input
(file → live), the gear (G1X Four → another pedal) or the decision maker (model fitting
→ LLM) can change without touching the rest.

```
 input              measurement          decision               output
┌───────────┐   ┌──────────────────┐   ┌──────────────────┐   ┌──────────────┐
│ audio/    │──▶│ analysis/        │──▶│ recommend/       │──▶│ report.py    │
│ io.py     │   │ features.py      │   │ engine.py        │   │ Markdown/JSON│
│ (F0006    │   │ compare.py       │   │ eq_model.py      │   │ (F0005: MIDI │
│  live)    │   │                  │   │ calibration.py   │   │  pedal)      │
│           │   │                  │   │                  │   │              │
└───────────┘   └──────────────────┘   └────────┬─────────┘   └──────────────┘
      ▲                                         ▼
 separation/ (F0003)                      catalog/ (F0002)
 song → guitar
```

## Modules

`tests/test_architecture.py` checks which layer can import which. A new folder is added
there and to this table.

| module | responsibility | must not |
|---|---|---|
| `audio/io.py` | read files, mono, resample, trim | analyze or decide |
| `separation/demucs.py` | song → guitar track, with Demucs imported only when used (F0003) | be imported by other modules than `service.py`; analyze |
| `separation/cache.py` | store each separated guitar by content and model; export it | know which model runs |
| `separation/stem.py` | `Stem` and `SeparationError`, shared by the two above | — |
| `analysis/frames.py` | shared windowing and spectra | — |
| `analysis/spectrum.py` | third-octave curve (median) and its noise | know about knobs |
| `analysis/pitch.py` | f0 per frame (YIN) | — |
| `analysis/harmonics.py` | harmonic richness, inharmonicity | — |
| `analysis/dynamics.py` | onsets, sustain, range, tail (RT60), dry gaps | — |
| `analysis/effects.py` | onset autocorrelation (delay), modulation in long notes | — |
| `analysis/features.py` | `ToneProfile`: gathers all the measurements | know about amplifier controls |
| `analysis/separated.py` | `ToneProfile` of a guitar separated from a song, with more uncertainty where the rest of the song is louder (B0003) | know which model separated it |
| `analysis/compare.py` | `ToneDiff`: reference − mine, median of refs, uncertainty, register | suggest changes |
| `recommend/eq_model.py` | shape of each knob and robust fit with selection | decide the order or write text |
| `recommend/calibration.py` | dB per 10 points for each knob: sweep and learning; persistence | read audio |
| `recommend/engine.py` | `ToneDiff` → `Suggestion` (Gain, compressor, EQ, graphic EQ, effects) | read files or call the network |
| `recommend/device.py` | `Suggestion` + patch → real block and parameter (F0002) | read files or change what is suggested |
| `evaluation/` | synthetic guitar, effects with known parameters, cases and runner | be used in production |
| `catalog/` | effects and parameters per device (JSON); `loader.py` validates them and `patch.py` reads the patch written as text | decide what to suggest |
| `songs/model.py` | shape of a song sheet and its errors by field (F0011) | read files or give advice |
| `songs/lint.py` | assembly rules of a sheet, with the roles and ranges of `catalog/` | reject a sheet |
| `songs/apply.py` | patch of a sheet for `compare`, and changes of a report back to the sheet (F0013) | read or write files |
| `songs/io.py` | folder, names, versions, reading, creation and safe writing of sheets | validate them |
| `songs/render.py` | sheet, list, issues and saved changes as terminal text | read files |
| `advise/request.py` | fields sent to the LLM, prompt and reply schema (F0004) | use the network |
| `advise/client.py` | call to the Claude API; the only module that sends user data over the network | choose what is sent or check the reply |
| `advise/check.py` | reply → `Advice`: discards what the catalog, the patch or the measurements do not support | correct a step |
| `advise/render.py` | plan and preview as terminal text | decide |
| `tabs/` | practice tab format (F0012): `schema.py` validates it and `files.py` reads it from disk | know about audio or the web |
| `report.py` | format the result (strict JSON v0.5, Markdown) | compute |
| `service.py` | use cases: compare and learn, song sheets, advice, validate a tab; shared by CLI, web and evaluation | format or know about HTTP |
| `cli.py` | analyze, separate, compare, calibrate, catalog, song, advise, tab, evaluate, serve | contain analysis logic |
| `web/server.py` | local server (stdlib), `POST /api/compare` (+ `learn`, `ref_segments`), static files | analyze; listen outside 127.0.0.1 |
| `web/songs.py` | `/api/songs` (list, `sheet`, `new`, `save`, `apply`): sheets by name, never by path, as the JSON the views draw (F0013, F0015) | change a sheet without `service.py` |
| `web/live.py` | sessions of the live mode: measurements of the references and one update after another (F0006) | keep audio |
| `web/static/` | interface (HTML/CSS/JS without a build): `app.js` starts the views and routes between them | compute audio measurements; the waveform and the playback volume serve to choose and to listen, and are never a result |
| `web/static/js/` | one ES module per view (`upload.js`, `report.js`, `iterations.js`) and what they share (`dom.js`, `format.js`, `state.js`, `history.js`, `songs.js`, `target.js`). `charts.js` draws the charts of a report and `wording.js` writes the sentences that sum it up (F0016). `live.js` listens through `live-worklet.js`, which runs in the audio thread. `upload.js` leaves its listening card to `listen.js` (page), `player.js` (sound) and `range.js` (arithmetic) | import another view, except `upload.js` and `live.js`, which open the report; touch the DOM in `wording.js` |
| `web/static/js/sheets/` | the song views (F0015): `list.js` ("Canciones"), `view.js` ("Ficha"), `draw.js` draws a setup, `editor.js` keeps the unsaved text and `api.js` makes the requests. Its styles are in `sheets.css` | validate a sheet; choose the starting point without `songs.js` |
| `web/static/js/practice/` | the practice view: `file.js` opens the tab, `schema.js` validates it, `song.js` says what comes next and for how long, `player.js` sounds, `sheet.js` draws the tab, `neck.js` says what the hand holds and what comes next, `instrument.js` draws it with `fretboard.js` (2D) or `guitar/` (3D) and `view.js` connects them | send the tab to the server; touch the DOM in `schema.js`, `song.js`, `neck.js` or `player.js` |
| `web/static/vendor/three/` | Three.js, unmodified (ADR-0007); only `practice/guitar/` imports it, and it loads when 3D is chosen | be edited by hand |

## Decision flow (F0009)

```
profile (mine) ──┐
profiles (refs) ─┴─▶ compare: median, σ = my noise ⊕ refs noise ⊕ disagreement, weights by register
                      └─▶ engine: Gain (crest+sustain) → Compressor → effects → EQ fit (σ ×1.5 if
                          the effects differ) → graphic EQ (residual) → notes/warnings
                            └─▶ device: each suggestion → block · parameter · value (catalog + patch)
```

## Advice flow (F0004)

```
report.json ─┐
song sheet ──┼─▶ request: picked fields ──▶ client ──▶ Claude API
catalog ─────┘        │ (--dry-run stops here)            │
                      └────────▶ check ◀── JSON reply ◀───┘
                                   └─▶ render: plan, resulting patch, discarded steps
```

Only `tonematch advise` starts it (ADR-0006).

## Data conventions

- Internal audio: `numpy.float32`, mono, 44,100 Hz, range [-1, 1].
- Differences: always `reference − mine` (positive = I am missing it).
- Curve: 20 third-octave bands (100 Hz–8 kHz), dB, zero weighted mean (shape, not
  volume).
- Uncertainty: σ per band; decisions are made in standard errors, not in fixed dB.
- Broad bands (5): dB relative to the total energy between 80 Hz and 10 kHz (interface).
- Knobs: generic 0–100 scale; calibration gives the dB per 10 points;
  `recommend/device.py` translates them to the real range of each parameter.
- Strict JSON report (no NaN/Infinity) with `report_version` (0.5 today); raise it when
  the shape changes. The web interface consumes it as is.
- Separated guitars: `~/.tonematch/separated/`, only from the command line; the web server stores
  no audio (ADR-0005).
- Take history: only in the browser (`localStorage`), not on the server.

## Web interface flow (F0007)

```
browser ──multipart──▶ web/server.py ──▶ service.run_comparison() ──▶ report.to_dict()
    ▲                         │ (files in a temporary folder, then deleted)        │
    └────────── JSON v0.5 ◀───┴────────────────────────────────────────────────────┘
```

## Practice view flow (F0012)

```
file on the computer ──File API──▶ file.js ──▶ schema.js (errors by field) ──▶ song.js
                                                                                 │
                                    view.js ◀── what already sounded ── player.js┤
                                       │                              (Web Audio)│
                                       ├──────────▶ sheet.js ◀───────────────────┤
                                       └─▶ neck.js ─▶ instrument.js (F0014)       │
                                              ▲                                  │
                                              └──────────────────────────────────┘
```

The server only delivers the static files. `tabs/schema.py` and `practice/schema.js`
apply the same rules: `examples/tabs/invalid/expected.json` lists the errors that both
must report, and `tests/tabs/` and `tests/web/practice.test.mjs` check them.
