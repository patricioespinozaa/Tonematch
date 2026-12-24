# Proposal

Feature record: [F0016](../../../../docs/features/F0016-redesign-comparison-views.md).

## Why

The report shows four indicators before the first change and is about 4,300 px tall on a phone.
Amber marks both what is missing and what is in excess, so it does not say which way to turn a
knob. On a phone the table of bands shows no value without scrolling, and the labels of the curve
cannot be read.

## What Changes

- The report opens with the knob to move. The character, the profile and the effects are folded.
- Amber means "te falta" and blue means "te sobra" in every chart and table.
- The navigation has two levels: sections, and the steps of a comparison.
- The Iteraciones view says if you are closer and what you changed in each take. Its table of bands
  fits three takes in 390 px.
- In the Subir view the file names are not cut and the button says what will be compared.

**Out of scope**

- The Canciones and Ficha screens (F0015) and the practice view.
- Measurements, suggestions, the JSON report and the HTTP endpoints.

This change modifies the Subir, Informe, Iteraciones and En vivo views. It adds none.

## Capabilities

### New Capabilities

- `comparison-views`: how the comparison views present the report and the takes.

### Modified Capabilities

None. Listening, choosing the range, the song sheets and the live mode keep their requirements.

## Impact

- **New code:** `web/static/js/wording.js` and `web/static/js/charts.js`.
- **Modified code:** `index.html`, `app.css`, `app.js`, `report.js`, `iterations.js`, `upload.js` and
  `live.js` in `web/static/`, and the list of static files in `web/server.py`.
- **Documentation:** `CHANGELOG.md` and `docs/architecture.md`.
- **Dependencies:** none.
