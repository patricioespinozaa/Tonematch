# Design

## Context

Step 1 of F0014 left `neck.js`, which says what the hand does at each position without drawing it.
The requirements are in `specs/`. The choice of library is in
[ADR-0007](../../../../docs/adr/ADR-0007-three-js-served-locally.md).

## Goals / Non-Goals

**Goals:** a guitar that its owner recognizes, with frets where they really are.

**Non-Goals:** photographic realism, or a catalog of guitars.

## Architecture

```
view.js ─▶ instrument.js ─┬─▶ fretboard.js            (2D)
                          └─▶ guitar/scene.js          (3D, loaded on demand)
                                ├─ model.js ─ mesh.js  shapes, from spec.js
                                └─ geometry.js         string and fret → point, from spec.js
```

- `spec.js` holds the measurements in millimetres and says if each one is published, measured on a
  photo or assumed.
- `geometry.js` only does arithmetic, so Node tests it without a browser.
- `instrument.js` chooses the drawing. Both have `show(hand)`, with what `handAt()` returns.
- Only `scene.js`, `model.js` and `mesh.js` import Three.js.

**Sources of the measurements.** Published by the maker: 22 frets, 648 mm scale, 305 mm radius, 42 mm
nut, 57 mm at the last fret, 10.5 mm between strings at the bridge, neck depth and string gauges.
Measured on photos of the front and the back, with the fret spacing as the ruler: outlines, pickups,
bridge, controls, headstock and covers. Assumed: depth of the body, tilt of the headstock and heights
of the parts.

## Contracts and Data

- The preference `neckView` (`"2d"`, `"neck"` or `"guitar"`, `"2d"` by default) joins the ones saved in
  `localStorage`. `neck` still says if anything is shown.
- `highestFret(song, measure, track)` joins `neck.js`.
- CLI, API, tab format and JSON report: N/A.

## Audio and Heuristics

N/A.

## Security, Rights and Gear

- The library is served from the allowlist and its hash is tested. Nothing is requested from outside.
- No photo and no logo of the maker is in the repository. The model is drawn with code.
- Nothing is sent to the pedal.

## User Experience

| state | what is shown |
|---|---|
| "Mástil 2D" (default) | the 2D fretboard |
| loading 3D | the 2D fretboard, until the model is ready |
| "Mástil 3D" | the neck, from the nut to the last fret of the section |
| "Guitarra 3D" | the whole guitar, tuners up |
| no WebGL, or the files fail to load | the 2D fretboard and a message |
| a fret beyond the 22nd | a message; the note stays in the tab and in "Sigue" |
| "Mástil" not checked | nothing, and no selector |

Components of the ToneMatch design system: Fretboard (its card and legend), Segmented and Transport.
Tokens: `mine` for what sounds and `text` for what comes next, read from the CSS. The canvas is as
high as the 2D fretboard, so what step 1 guarantees about the measure in view does not change. It is
hidden from screen readers, which read "Sigue: …".

## Decisions

| # | decision | discarded alternative | why |
|---|---|---|---|
| 1 | Neck view in the order of the tab, whole guitar with the tuners up | one orientation for both | the first is read next to the tab; the second is how a guitar is recognized. A mirrored guitar would be left-handed |
| 2 | On a narrow screen, the neck ends at the highest fret used | always 12 frets | each fret is about twice as wide |
| 3 | Draw on each change, not on each frame | an animation loop | a paused tab uses no battery |
| 4 | 2D by default | 3D by default | 2 MB and a graphics context only for who wants them |
| 5 | Marks ignore the light of the scene | lit marks | their color is the same as in the tab from any angle |

## Risks / Trade-offs

- [Dragging up or down on a phone scrolls the page instead of turning the guitar] → on purpose: the
  card stays on screen and would trap the scroll. Dragging sideways turns it.
- [In "Guitarra 3D" the frets are a few pixels wide] → marks are at least 3 px in radius, so they show
  where the hand goes; to tell strings apart there is "Mástil 3D".
- [Neighbouring marks of a chord touch] → the strings are 7 mm apart, as on the guitar; the numbers
  are in the tab and in "Sigue".
