# Proposal

Feature record: [F0014](../../../../docs/features/F0014-mastil-del-practicador.md).

## Why

The 2D fretboard says where to put the hand on any guitar. The player asked to see it on their own:
the same shape, inlays and string spacing that they have in their hands (issue #21, step 2).

## What Changes

- The practice view can replace the 2D fretboard with a 3D model of the player's guitar, an Ibanez
  GRX120SP. It shows the neck up close or the whole guitar, and lights up the same notes.
- A selector next to the "Mástil" box chooses between "Mástil 2D", "Mástil 3D" and "Guitarra 3D".
- The model can be turned by dragging.
- Three.js is added, served by ToneMatch and loaded only when 3D is chosen
  ([ADR-0007](../../../../docs/adr/ADR-0007-three-js-served-locally.md)).

It changes the Practicar view.

**Out of scope**

- Which finger to use: the tab format does not say it, and the view does not guess it.
- Other guitars, or building one from photos automatically.
- An exact replica: there is no logo, no photo texture and no belly cut on the back.
- A drawn hand, or the movement of slides and bends.

## Capabilities

### New Capabilities

- `practice-guitar-3d`: a 3D guitar that follows the tab.

### Modified Capabilities

None. The rules of `practice-fretboard` on what sounds and what comes next also hold in 3D.

## Impact

- **New code:** `js/practice/guitar/`, `js/practice/instrument.js`, `vendor/three/`.
- **Modified code:** `js/practice/view.js`, `neck.js` and `preferences.js`, `index.html`, `app.css`
  and the list of static files in `web/server.py`.
- **Dependencies:** Three.js 0.188.0 in the browser; none in Python. The tab format and the JSON
  report do not change.
