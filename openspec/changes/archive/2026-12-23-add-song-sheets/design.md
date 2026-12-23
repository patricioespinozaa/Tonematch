# Design

## Context

The motivation is in `proposal.md` and the requirements in `specs/`. Today `tonematch` stores
nothing per song. `cli.py` and the web go through `service.py`, and the `analysis/` and
`recommend/` layers are not touched.

## Goals / Non-Goals

**Goals:**

- A stable, versioned format that can be validated without the pedal.
- Rules as pure functions, easy to add and test.

**Non-Goals:**

- Defining the web view for sheets. The visual proposal is exploratory until it is added to the
  requirements.

## Architecture

```
cli.py song …  ──▶ service.py (create_song, load_song, validate_song, list_songs)
                        │
                        ├─▶ songs/io.py      read/write JSON, sheets folder
                        ├─▶ songs/model.py   dataclasses + shape validation
                        └─▶ songs/lint.py    rules L-01…L-07 → list of Issue, with catalog/
cli.py ──▶ songs/render.py  sheet, list and issues → text
```

- **Role of each block.** The rules look at roles, not at individual names: `dynamics`, `gate`,
  `gain`, `amp_sim`, `cabinet`, `modulation`, `delay` and `reverb`. The role is the category
  of the block in the F0002 catalog, with a few exceptions listed in `songs/lint.py` (gates and
  pitch effects).
- **Unknown block:** not an error. It is accepted with an informational warning and is left out of
  the rules that depend on the role (except L-05, which only counts).
- **No heavy work:** everything is reading JSON and pure rules.

## Contracts and Data

### Interface

| command or function | input | output | errors | consumer |
|---|---|---|---|---|
| `tonematch song new <slug> [--dir]` | lowercase slug with hyphens | creates `<dir>/<slug>.json` from the template | 2: already exists, invalid slug | musician |
| `tonematch song list [--dir]` | — | table: slug, title, artist, tuning, memories | — | musician |
| `tonematch song show <slug\|path> [--dir]` | — | Markdown per patch | 1: does not exist or is not valid | musician |
| `tonematch song validate <slug\|path>… [--json]` | one or more sheets | errors and warnings; with `--json`, a list of objects `{file, level, rule, path, message}`, where `level` is `error`, `warning` or `info` | 1: there are errors | musician, CI |
| `service.validate_song(data) -> ValidationResult` | dict | `song`, `issues`, `errors`, `warnings` | — | CLI, F0013, future web |

### Data formats

| structure | change | version | compatibility |
|---|---|---|---|
| Song sheet | new | `song_version` "1.0" | — |

The values in the example are in Spanish because the musician writes them.

```json
{
  "song_version": "1.0",
  "title": "R U Mine?",
  "artist": "Arctic Monkeys",
  "tuning": ["E", "A", "D", "G", "B", "E"],
  "tempo": [{ "from_measure": 1, "bpm": 97 }],
  "sources": [
    { "url": "https://…", "note": "equipo usado en la grabación" }
  ],
  "patches": [
    {
      "id": "riff",
      "name": "R U Mine",
      "slot": 52,
      "role": "toda la canción",
      "pickup": "puente",
      "amp": {
        "model": "Freeman GA-20RT",
        "channel": "Clean",
        "controls": { "Gain": 2, "Bass": 7, "Middle": 4, "Treble": 6, "Reverb": 1 }
      },
      "chain": [
        { "block": "NYC Muff", "params": { "Sustain": 70, "Tone": 58, "Balance": 100, "Volume": 55 } },
        { "block": "ZNR", "params": { "Detect": "GTRIN", "Depth": 100, "Threshold": 50, "Decay": 15 } },
        { "block": "FD Spring", "params": { "Color": 0, "Lo": 60, "Hi": 70, "Mix": 12 } }
      ],
      "tweaks": [
        { "if": "suena embarrado", "then": "Sustain 65 y Bass del ampli en 6" }
      ],
      "lint_ignore": []
    }
  ],
  "technique": ["Bajar el volumen de la guitarra a 7-8 para controlar el fuzz"],
  "status": { "patch_saved": true, "tested_with_recording": true }
}
```

| field | type | required | notes |
|---|---|---|---|
| `song_version` | text | yes | "1.0" |
| `title`, `artist` | text | yes | |
| `tuning` | 6 texts | yes | from the 6th to the 1st; notes A–G with an optional `#` or `b` |
| `tempo` | list `{from_measure, bpm}` | no | the tempo changes, in order |
| `sources` | list `{url, note}` | no | links only |
| `patches[].id` | text | yes | unique within the sheet |
| `patches[].slot` | integer 0–99 | no | pedal memory |
| `patches[].amp.channel` | `Clean` · `Drive` | yes | |
| `patches[].amp.controls` | object name → number | yes | free-form, depends on the amp |
| `patches[].chain[]` | `{block, params}` | yes (may be empty) | in signal order |
| `patches[].chain[].params` | object name → number or text | yes | `Detect: "GTRIN"`, `Tail: "On"` |
| `patches[].tweaks[]` | `{if, then}` | no | fine adjustments |
| `patches[].lint_ignore[]` | `{rule, reason}` | no | R-12 |
| `firmware` | text | no | version of the pedal it was built with |
| `technique` | list of texts | no | |
| `status` | object of booleans | no | |

### Inputs and outputs

| input or output | location | format | volume |
|---|---|---|---|
| User sheets | `~/.tonematch/songs/` (or `--dir`) | JSON | < 10 KB each |
| Example sheets | `examples/songs/` in the repo | JSON | 6 files |
| Template | `src/tonematch/songs/template.json` | JSON | 1 file |

## User Experience

```
$ tonematch song validate ~/.tonematch/songs/delusions-of-saviour.json
delusions-of-saviour.json · patch "b-ms800"
  aviso L-01 amp.channel es "Drive" y la cadena tiene MS 800 (simulador de ampli). Dos etapas de ampli suelen sonar embarradas: pasa el ampli a Clean.
delusions-of-saviour.json: Ficha válida con 1 aviso.
```

```
$ tonematch song show r-u-mine
# R U Mine? · Arctic Monkeys

Afinación: estándar (E A D G B E) · 97 BPM

## Patch 52 · R U Mine (toda la canción)

Pastilla: puente

| Ampli | Canal | Gain | Bass | Middle | Treble | Reverb |
| --- | --- | --- | --- | --- | --- | --- |
| Freeman GA-20RT | Clean | 2 | 7 | 4 | 6 | 1 |

1. **NYC Muff**: Sustain 70 · Tone 58 · Balance 100 · Volume 55
2. **ZNR**: Detect GTRIN · Depth 100 · Threshold 50 · Decay 15
3. **FD Spring**: Color 0 · Lo 60 · Hi 70 · Mix 12

- Si suena embarrado → Sustain en 65 y Bass del ampli en 6
```

- **Messages:** in Spanish, with the field path and what to do. Warnings explain why (text from
  R0002 §4.2).
- **Vocabulary:** block and parameter names are the ones ToneLib Zoom shows, to copy them without
  translating.

## Decisions

| # | decision | discarded alternative | why | who / when |
|---|---|---|---|---|
| 1 | JSON | YAML or TOML | stdlib, same format as the report and the catalog | author, 2026-12-23 |
| 2 | Assembly rules are warnings, not errors | block the sheet | they are heuristics by ear (R0002); there are valid cases for breaking them | author, 2026-12-23 |
| 3 | Rules by block role | rules by name | they survive new blocks and move to the F0002 catalog without a rewrite | author, 2026-12-23 |
| 4 | User sheets outside the repo; examples inside | everything in the repo | sheets are personal data; the examples serve as documentation and as tests | author, 2026-12-23 |
| 5 | Closed schema | accept extra fields | prevents lyrics, tabs or audio from slipping in (rule 5), and typos | author, 2026-12-23 |
| 6 | Real amp with free-form controls | fixed Freeman schema | other users have other amps | author, 2026-12-23 |
| 7 | Do not read ToneLib formats | import patches from ToneLib | rule 9 of `CLAUDE.md` | author, 2026-12-23 |
| 8 | `firmware` is optional | required | a sheet is useful even if the version is unknown; an unknown block already gives a warning | author, 2026-12-23 |
| 9 | Block roles and parameter ranges come from the F0002 catalog | a separate `songs/blocks.py` | F0002 reached `main` before this change was implemented | author, 2026-12-23 |

## Audio and Heuristics

- **Component:** assembly rules L-01 to L-07 (heuristics, no audio).
- **Version:** `LINT_VERSION = "1.0"` at the top of `songs/lint.py`, and the list of rules with their
  id. Changing a rule raises the version and is noted in the F0011 history.
- **Evaluation:** each rule has one case that triggers it and one that does not (see `tasks.md`). The
  six example sheets must not give warnings without a justified `lint_ignore`.
- **Cost and limits:** negligible.
- **Reproducibility:** `pytest tests/songs`.
- **No impact on `tonematch evaluate`:** it does not touch `analysis/` or `recommend/`.

## Security, Rights and Gear

- **Copyright:** the sheet stores only the user's own values and links. The closed schema (R-09)
  prevents embedding lyrics, tabs or audio.
- **External services:** none.
- **Secrets:** N/A.
- **Pedal:** nothing is written to the device.
- **Trademarks:** block names are the ones the editor shows; they are used as a reference, as in the
  catalog.

## Risks / Trade-offs

| risk | impact | mitigation |
|---|---|---|
| Block names change with the firmware | medium | store an optional `firmware` in the sheet; an unknown block is a warning, not an error |
| Rules so strict that they annoy | low | warnings with `lint_ignore` and a reason |
| Values set by ear that do not work on other gear | medium | the sheet says what gear it is for (`amp.model`, pickup); F0013 refines it with tonematch |

**Dependencies:** the F0002 catalog, already in `main`.

## Open Questions

- Does the sheet store the last comparison report or only link to it? It is decided in F0013 and does
  not change this format.
