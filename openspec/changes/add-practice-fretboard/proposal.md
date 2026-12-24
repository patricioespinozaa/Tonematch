# Proposal

Feature record: [F0014](../../../docs/features/F0014-mastil-del-practicador.md).

## Why

A tab says which string and fret to play, but the player has to translate that to the neck
while reading. That is one more thing to do at tempo, on top of counting and palm muting.

## What Changes

- The practice view draws a 2D fretboard under the tab. It lights up the strings and frets
  that sound at the cursor and outlines the next ones.
- The fretboard stays at the bottom of the screen while the tab scrolls, and a "Mástil" box
  hides it.
- While the fretboard is shown, the current position and its pause button also stay in view.

It changes the Practicar view.

**Out of scope**

- The 3D guitar, which is the second step of F0014. It needs an ADR first (project rule 11).
- Which finger to use: the tab format does not say it, and the view does not guess it.
- Drawing the path of slides, grace notes and other techniques. The tab still shows them.
- Left-handed or upside-down necks.

## Capabilities

### New Capabilities

- `practice-fretboard`: a fretboard that follows the tab.

### Modified Capabilities

None.

## Impact

- **New code:** `js/practice/neck.js`, `js/practice/fretboard.js`.
- **Modified code:** `js/practice/view.js`, `js/practice/preferences.js`, `index.html`,
  `app.css` and the list of static files in `web/server.py`.
- **Dependencies:** none. The tab format and the JSON report do not change.
