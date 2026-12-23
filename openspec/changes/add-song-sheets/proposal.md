# Proposal

Feature record: [F0011](../../../docs/features/F0011-fichas-de-cancion.md).

## Why

The setup of each song lives in screenshots, notes and conversations: the amp does not store
presets and the pedal patch does not say where each value came from. Moving to another song
repeats the same mistakes (R0002: two parameters suggested backwards, noise from stacking gain,
misplaced gate).

## What Changes

- JSON sheet format with `song_version` (see `design.md`).
- `songs/` module: model, reading and writing, shape validation and assembly rules (warnings).
- `tonematch song new | list | show | validate` commands.
- Sheet template and six example sheets in `examples/songs/`, based on R0002.
- Section in `README.md` with the steps to add a song.

**Out of scope**

- Writing the patch to the pedal (F0005, with backup and dry run by rule 9).
- Reading or importing ToneLib files (rule 9: proprietary formats are not used).
- Automatically translating the original gear to pedal blocks: the sheet records the decision, it
  does not make it.
- Storing audio, lyrics or tablature inside the sheet (rule 5). The tab goes separately and
  outside the repo (F0012).
- A view for sheets in the web interface.

**Later**

- A view for sheets in `tonematch serve`, next to the report.
- Using the sheet as the starting point of `compare` and saving to it what is marked as "Aplicado"
  (F0013, reserved).
- Validating the real ranges of each parameter with the catalog, when F0002 is complete. Until
  then only known block names are validated.
- Exporting the sheet to Markdown or PDF for printing.

## Capabilities

### New Capabilities

- `song-sheets`: song sheet format and commands to create, list, show and validate it.
- `song-sheet-checks`: assembly warnings (L-01 to L-06) about the chain and the amp.

### Modified Capabilities

None.

## Impact

- **New code:** `src/tonematch/songs/`, `examples/songs/`, `tests/songs/`.
- **Modified code:** `cli.py` (`song` group) and `service.py`.
- **Documentation:** `README.md` and `docs/architecture.md`.
- **Dependencies:** none new. It does not change the JSON report or touch `analysis/` or
  `recommend/`.
