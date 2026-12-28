# Changelog

Changes that a user of ToneMatch can notice. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Suggestions name the real block and parameter of the Zoom G1X Four. Describe
  your patch with `--patch` or in the web interface to get exact values (F0002).
- `tonematch compare --mix` uses a full song as the reference: it separates the
  guitar on your computer and keeps it for the next run. `tonematch separate`
  saves that guitar to a file (F0003).
- `tonematch catalog` lists the pedal's effects and their ranges (F0002).
- The Subir view plays your recording and the reference, switches between them
  while they sound, and lets you choose the range on the waveform (F0008).
- Each reference can have its own range in the web interface (F0008).
- Song sheets: `tonematch song new`, `list`, `show` and `validate` save the setup of
  each song and warn about known assembly mistakes. Six example sheets in
  `examples/songs/` (F0011).
- `tonematch advise` asks an LLM for a plan from a report, your patch and, if you
  want, a song sheet. It needs your own API key and sends those data to Anthropic,
  never audio. `--dry-run` shows them first (F0004).
- Compare from a song sheet with `compare --song` or in the web interface, and save
  to it the changes you applied. `tonematch song apply` also saves the knobs of your
  amp. The previous sheet stays in a `.bak` file (F0013).
- Live mode in the web interface: play and see how far you are from the reference and
  which knob to move, without recording files (F0006).
- "Canciones" and "Ficha" views in the web interface: find a song by its pedal memory,
  see its amp knobs, pedal chain and warnings, add a song, correct its sheet and compare
  from it, without the terminal (F0015).
- "Practicar" view in the web interface: opens a tab from your computer and plays
  it with a metronome, a cursor, the count for each note, adjustable tempo and
  repetition. The tab never leaves the browser (F0012).
- The Practicar view shows a fretboard that follows the tab: it lights up the strings and
  frets that sound and outlines the next ones. The "Mástil" box hides it (F0014).
- "Mástil 3D" and "Guitarra 3D" in the Practicar view: the same notes on a 3D model of an
  Ibanez GRX120SP, which can be turned by dragging. It works offline (F0014).
- `tonematch tab validate` checks a tab and says which field is wrong (F0012).

### Changed

- The report in the web interface opens with the knob to move first, and folds the
  character, the frequency profile and the effects (F0016).
- Amber means that your tone lacks something and blue that it has too much, in the
  report, the live mode and the table of bands (F0016).
- Iteraciones says if you are closer, what you applied in each take and what it
  changed. The table of bands can be read on a phone (F0016).
- The top bar separates Comparar, En vivo, Canciones and Practicar from the steps
  of a comparison (F0016).
- JSON report 0.4: adds `device` and `value_db` (F0002).
- JSON report 0.5: adds `song` (F0013).

### Fixed

- Dry takes with short notes no longer trigger a reverb suggestion (B0001).
- The text of a song sheet can no longer clear or recolor the terminal: control
  characters are shown escaped (B0002).
- `compare --mix` asks for more evidence where the song covers the guitar, so separating
  it no longer causes the false Bass changes seen in the tests. When its low end is
  covered, the report says that Bass cannot be judged (B0003).
- A different delay, reverb or modulation is suggested before the EQ changes, as the
  warning of the report says (B0006).
- `tonematch advise` no longer sends the names of the songs used with `compare --mix`
  (B0005).

## [0.3.0] - 2026-11-30

### Added

- Calibration that learns from your own gear, and detection of reverb, delay and
  modulation (F0009).
- `tonematch evaluate`, an evaluation with known answers (F0009).

### Changed

- Suggestions come from a model fit that accounts for measurement error, instead
  of fixed rules (F0009).

## [0.2.0] - 2026-10-31

### Added

- Local web interface with `tonematch serve` (F0007).

## [0.1.0] - 2026-10-30

### Added

- Offline comparison of two recordings with suggestions (F0001).
