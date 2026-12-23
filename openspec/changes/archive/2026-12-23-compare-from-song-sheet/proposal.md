# Proposal

Feature record: [F0013](../../../../docs/features/F0013-comparar-desde-ficha.md).

## Why

A comparison starts from nothing even when the song already has a sheet: the patch has to be
typed again to get exact values. Afterwards, the values that worked stay in the report and the
sheet keeps the old ones, so the next session starts from an outdated setup.

## What Changes

- `compare --song` and the web form take the patch from a sheet.
- `tonematch song apply` and the report in the web interface save to the sheet the suggestions
  that were applied. The amp knobs, which the report cannot see, are saved with `--amp`.
- The previous sheet is kept in a `.bak` file.
- The JSON report says which sheet it came from (`report_version` 0.5).

**Out of scope**

- Creating or editing sheets in the web interface.
- Adding blocks that the patch does not have: the change is listed as pending by hand.
- Writing to the pedal (F0005).

## Capabilities

### New Capabilities

- `song-sheet-comparison`: compare from a sheet and save to it what was applied.

### Modified Capabilities

None.

## Impact

- **New code:** `songs/apply.py`, `web/songs.py`, `web/static/js/songs.js`.
- **Modified code:** `songs/io.py`, `songs/render.py`, `service.py`, `report.py`, `cli.py`,
  `web/server.py` and the upload and report views.
- **Documentation:** `README.md`, `CHANGELOG.md`, `docs/architecture.md`.
- **Dependencies:** none. `analysis/` and `recommend/` do not change.
