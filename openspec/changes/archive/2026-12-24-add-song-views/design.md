# Design

## Context

F0011 has the logic of the sheets and F0013 the first two endpoints. This change adds the views,
following the ToneMatch design system. The requirements are in `specs/`.

## Goals / Non-Goals

**Goals:** copy a setup at a glance with the guitar on; manage sheets without the terminal.

**Non-Goals:** a second set of validation rules in the browser, and new sheet fields.

## Architecture

```
app.js ─▶ sheets/list.js  ("Canciones")  ─┐
      └─▶ sheets/view.js  ("Ficha") ──────┼─▶ sheets/api.js ─▶ web/songs.py ─▶ service.py ─▶ songs/
              ├─ sheets/draw.js  amp, chain, warnings (DOM only)
              └─ sheets/editor.js  text, drafts, saving
```

- `songs/io.py` also reads a sheet from text, gives the version of a file and turns a title into a
  file name.
- `songs/lint.py` exposes the role it already knew for each block.
- `service.py` gains `open_song`, `add_song` and `edit_song`. They import only `songs/` and
  `catalog/`, as today.
- `web/songs.py` turns a sheet into the JSON of the view. It contains no rules.
- `js/songs.js` stays the only place that knows the starting point. The view asks it to choose one.
- The views have their own stylesheet, `sheets.css`, with the classes of the design system.

## Contracts and Data

| endpoint | input | output | errors |
|---|---|---|---|
| `GET /api/songs` | — | adds `folder`, and `tuning` and `version` per song | 403 |
| `GET /api/songs/sheet?name=N` | name in the list | `{name, version, text, song, issues}` | 400, 403 |
| `POST /api/songs/new` | `{title, artist}` | `{name}` | 400, 403 |
| `POST /api/songs/save` | `{name, version, text}` | the sheet, plus `saved` | 400, 403 |

- `song` is null if the sheet is not valid; then `issues` has its errors.
- `version` is a digest of the file. Saving with an old one is a 400.
- With errors in the text, saving answers 200 with `saved: false` and the errors, because the
  request was understood.
- The sheet format stays at 1.0 and the JSON report at 0.5.

## User Experience

Routes: `#canciones` and `#ficha/<name>`. The section "Canciones" is marked in both.

| view | state | what is shown |
|---|---|---|
| Canciones | loading | "Cargando tus canciones…" |
| | empty | "Todavía no hay canciones" and the form |
| | success | SongRow list, sheets with errors at the end, and the form |
| | error | Card with the message and "Reintentar" |
| Ficha | loading | "Cargando la ficha…" |
| | success | facts, Segmented (if there are several patches), AmpPanel, PatchChain, Tweaks, LintNotice |
| | sheet with errors | the errors by field and the editor open |
| | editing | text, "Guardar ficha" and "Descartar cambios"; errors above the text |
| | error | Card with the message and a way back to the list |

Components: SongRow, Card, Field, Button, Segmented, AmpPanel, PatchChain, Tweaks and LintNotice.
The design proposed a terminal command to add a song; a form with two Fields replaces it. The text
area of the editor is new: it takes the border, color and font of Field.

Each view has one primary button: "Crear ficha" in Canciones; "Comparar desde esta ficha" in Ficha,
replaced by "Guardar ficha" while editing.

## Audio and Heuristics

N/A: no analysis, and the assembly rules do not change.

## Security, Rights and Gear

- The endpoints check `Host` and `Origin` as the ones of F0013 do, and find sheets by name.
- What the sheet says always goes through `textContent`. Its links are only http or https, which the
  sheet validation already requires.
- The closed format still rejects lyrics, tabs and audio. Nothing is written to the pedal.

## Decisions

| # | decision | discarded alternative | why |
|---|---|---|---|
| 1 | Edit the sheet as text | a form per field | one format to learn, and the errors already name the field; a form can come later |
| 2 | Do not save a sheet with errors | save and warn | a sheet that worked must not stop working from the web |
| 3 | Refuse to save over a file that changed | last one wins | the report also writes to the sheet (F0013) |
| 4 | Validate only on the server | repeat the rules in JavaScript | two sets of rules drift apart |
| 5 | Name the file after the title, plus the artist if another song has it | ask for a file name | the user thinks in songs |

## Risks / Trade-offs

- [JSON is unfriendly] → the new sheet is complete and valid from the start, errors name the field
  and the line, and the guide is linked.
- [A draft is lost on closing the page] → the browser asks before leaving.
