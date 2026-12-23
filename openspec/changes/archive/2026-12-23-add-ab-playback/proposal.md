# Proposal

Feature record: [F0008](../../../docs/features/F0008-escuchar-y-elegir-tramo.md).

## Why

A comparison is only fair if both sides contain the same passage. Today the user finds that passage in
another program, writes down the seconds and types them in the Subir view. They also cannot hear, inside
ToneMatch, how far apart both sounds are. In addition, a single range is applied to every reference, although
the passage starts at a different second in the original and in each cover.

## What Changes

- New "Escucha y elige el tramo" card in the Subir view, shown as soon as there is a file.
- Waveform of your recording and of one reference at a time, with a selector when there are several.
- Range selection by dragging on the waveform, with the keyboard or by typing the seconds. The three stay
  in sync.
- Playback of the selected range, with a switch between your recording and the reference that keeps the
  position within the passage. Options to repeat and to match the volume.
- **Each reference has its own range.** `POST /api/compare` accepts a new optional field, `ref_segments`.
  `ref_start` and `ref_end` still work for all the references at once.
- The seconds fields move from the two upload cards to the new card.

It modifies the Subir view and adds no new view.

**Out of scope**

- Finding the matching passage automatically (alignment).
- Playing the audio from the report or from past takes: the audio is not kept.
- Changing speed or pitch, and recording from the browser.
- Ranges per reference in the CLI.

**Later**

- Zoom on the waveform for whole songs.
- Buttons to mark the start and the end while listening.

## Capabilities

### New Capabilities

- `take-playback`: listen to both sides in the browser and switch between them.
- `range-selection`: choose, for each file, the range that is compared.

### Modified Capabilities

None. There are no current specs for the web interface yet (F0007 predates OpenSpec).

## Impact

- **New code:** `web/static/js/range.js`, `web/static/js/player.js`, `web/static/js/listen.js`.
- **Modified code:** `service.py` (one range per reference), `web/server.py` (`ref_segments` and the
  allowlist), the Subir view, `index.html` and `app.css`.
- **Dependencies:** none new. The JSON report does not change.
