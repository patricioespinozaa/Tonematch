# Design

## Context

F0011 stores the setup of a song and F0002 turns suggestions into real parameters from a typed
patch. This change joins them. The requirements are in `specs/`.

## Goals / Non-Goals

**Goals:** start from the sheet, save what was applied, and never damage a sheet.

**Non-Goals:** editing sheets in the browser, and changing how suggestions are decided.

## Architecture

```
sheet ─▶ songs/apply.to_patch ─▶ service.run_comparison(song=…) ─▶ report.song
sheet ◀─ songs/io.save_sheet ◀─ songs/apply.apply_changes ◀─ report + changes applied
```

- `songs/apply.py` is pure: it takes the JSON of a sheet and returns a changed copy.
- `songs/io.py` writes it: backup, temporary file next to it, then rename.
- `service.apply_to_song` joins both for the CLI and the web, and validates the result before
  writing.
- `web/songs.py` turns requests into those calls. `js/songs.js` holds both controls, because the
  upload and report views share them.

## Contracts and Data

| command or endpoint | input | output | errors |
|---|---|---|---|
| `compare --song S [--song-patch P] [--dir D]` | sheet by name or path | the usual report | 2 |
| `song apply S --report R --changes N… [--amp K=V]` | JSON report, numbers from 1 | what was saved and what was not | 2 |
| `GET /api/songs` | — | `{songs: [{name, title, artist, patches: [{id, name, slot, amp, chain}]}], invalid: [name]}` | 403 |
| `POST /api/compare` | adds `song` and `song_patch` | the usual report | 400 |
| `POST /api/songs/apply` | `{song, report, changes}` | `{saved: [text], skipped: [text]}` | 400, 403 |

JSON report 0.5 adds `song`: `{file, title, artist, patch}` or null. `file` is a name without
folders, so a shared report does not reveal paths.

## User Experience

**Upload view, "Tu patch" card.** A Field with a select, "Punto de partida": "Escribir mi patch"
and one option per patch of each sheet. The last choice is remembered in the browser.

**Report view, below the suggestions.** A Card with the name of the sheet, a ghost Button
"Guardar en la ficha" and the result.

| state | what is shown |
|---|---|
| no sheets, or the list fails | the upload view as before |
| sheet chosen | chain and amp; the text field is hidden |
| sheets with errors | their names and the command that explains the errors |
| nothing marked | disabled button, and what to do |
| changes marked | how many will be saved, and that a `.bak` is kept |
| saved | lists "Guardado en la ficha" and "Sin guardar" |
| error | the message in the same place; the changes can be sent again |

Components: Card, Field, Button (ghost) and Checkbox of the ToneMatch design system, with its
tokens. The select is new: it takes the size, border and colors of the text field. The primary
button of each view stays the same.

## Decisions

| # | decision | discarded alternative | why |
|---|---|---|---|
| 1 | Save the change (delta), not the final value of the report | write the last value | two suggestions can move one parameter and only one may be applied |
| 2 | Skip a value that changed since the comparison | overwrite it | saving twice would move it twice |
| 3 | The browser sends the report back | keep reports on the server | the server stores nothing (F0007) |
| 4 | Check `Host` and `Origin` in the sheet endpoints | trust 127.0.0.1 | any website can send requests to a local server |
| 5 | Amp knobs only by hand (`--amp`) | guess them from the report | the report does not know the scale of the amp |

## Risks / Trade-offs

- [A report is a file anyone can edit] → the result is validated as a sheet before writing.
- [Two programs change the sheet at once] → the last one wins; the `.bak` has the previous one.
- [A sheet written by hand loses its line breaks] → the writer keeps short objects in one line.
