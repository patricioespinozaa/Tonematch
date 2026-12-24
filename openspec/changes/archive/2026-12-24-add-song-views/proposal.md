# Proposal

Feature record: [F0015](../../../../docs/features/F0015-vistas-de-canciones.md).

## Why

Song sheets can only be created, read and validated from the terminal. The web interface starts a
comparison from them (F0013) but shows only the names of the blocks, so copying a setup to the amp
and the pedal still needs `tonematch song show`.

## What Changes

- **New view "Canciones":** every sheet in the folder, ordered by pedal memory, and a form to add a
  song.
- **New view "Ficha":** the amp, the pedal chain, the fine adjustments and the assembly warnings of
  one song. It starts a comparison from the patch on screen and edits the sheet as text.
- Endpoints to read, create and save one sheet. An edit with errors is never written.

**Out of scope**

- Deleting or renaming sheets.
- A field-by-field form: the sheet is edited as the same JSON the terminal uses.
- Writing to the pedal (F0005) and opening the tab of a song (F0012).
- The two-level navigation and the redesign of the current views (F0016).

## Capabilities

### New Capabilities

- `song-views`: see, create and edit song sheets in the web interface.

### Modified Capabilities

None.

## Impact

- **New code:** `web/static/js/sheets/`, `web/static/sheets.css`.
- **Modified code:** `songs/io.py`, `songs/lint.py` (role of a block), `service.py`,
  `web/songs.py`, `web/server.py`, `web/static/js/songs.js` and `target.js`.
- **Views:** adds two. The upload view only reloads its list of sheets.
- **Documentation:** `README.md`, `CHANGELOG.md`, `docs/architecture.md`.
- **Dependencies:** none. `analysis/`, `recommend/`, the sheet format and the JSON report do not
  change.
