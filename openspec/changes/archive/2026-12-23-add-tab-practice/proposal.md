# Proposal

Feature record: [F0012](../../../../docs/features/F0012-practicador-de-tablaturas.md).

## Why

With the tone already set up, the hard part is playing it: reading the rhythm, knowing which notes
are palm muted and counting the gallop. A prototype made for one song answered those questions better
than written explanations (R0002 §4.4), and tab sites charge for slow speed and looping.

## What Changes

- JSON tab format with `tab_version` (see `design.md`) and a `tonematch tab validate` validator.
- `#practicar` view in the web interface: loads the file from the computer (it is read in the
  browser, not uploaded to the server).
- Drawing of the tab: 6 strings with the tuning, two measures per row, palm mute, open notes, ties,
  grace notes, slides and slurs.
- Playback: metronome and a tone per note, synchronized cursor, count under each note, 4-click
  count-in.
- Controls: tempo; repeat measure, section or song, or no repeat; previous/next measure and note;
  click on a note or measure to start there; keyboard shortcuts; turn the click and the tone on or
  off separately.
- Sections and several tracks (guitars) with a selector.
- Tempo and time-signature changes (4/4, 2/4, 3/4) within the song.
- Two **synthetic** example tabs (made-up riffs) in `examples/tabs/`.

**Out of scope**

- Audio of the original recording (copyright) or synchronization with YouTube or Spotify.
- Importing automatically from Songsterr, Ultimate Guitar or Guitar Pro.
- Transcribing audio to tab.
- Evaluating whether the musician played well (listening to the microphone): it would be another
  feature on top of F0006.
- A visual tab editor: the tab is written in JSON.

**Later**

- A minimal visual editor (click to place a note in a slot).
- Importing Guitar Pro or MusicXML files exported by the user.
- Expression pedal or footswitch as "next measure" (over MIDI, F0005).
- Automatic gradual tempo increase ("speed trainer").
- Opening the tab from the song sheet (F0011) with a local path.

## Capabilities

### New Capabilities

- `tab-format`: JSON format of a practice tab and its validation.
- `tab-practice`: view to read, hear and repeat a tab with a metronome.

### Modified Capabilities

None. There are no current specs for the web interface yet (F0007 predates OpenSpec).

## Impact

- **New code:** `src/tonematch/tabs/`, `web/static/js/practice/`, `examples/tabs/`, `tests/tabs/`.
- **Modified code:** `cli.py` (`tab validate`), `service.py`, the allowlist in `web/server.py`,
  `index.html` and `app.css`.
- **Rules:** rule 2 of `CLAUDE.md`, which today says the web only shows the report, is adjusted, and
  so is `docs/architecture.md`.
- **Dependencies:** none new. It does not change `POST /api/compare`.
