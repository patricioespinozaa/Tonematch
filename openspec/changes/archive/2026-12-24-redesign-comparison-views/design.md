# Design

## Context

The views grew with F0007, F0008, F0009, F0013 and F0006. The redesign was drawn before the last
three, so it is adapted to keep them. The requirements are in `specs/`.

## Goals / Non-Goals

**Goals:** say what to move first, one meaning per color, and views that can be read on a phone.

**Non-Goals:** new measurements, new endpoints, and the views of songs and practice.

## Architecture

Only `web/static/` changes, plus the list of static files in `web/server.py`. No package imports
change.

| module | responsibility |
|---|---|
| `js/wording.js` (new) | the sentences that sum up a report or a set of takes. Pure: no page, so Node tests it |
| `js/charts.js` (new) | the charts drawn from a report: curve, difference per band, profile and character |
| `js/report.js` | the Informe view: puts the sentences, the changes and the charts in place |
| `js/iterations.js` | the Iteraciones view |
| `app.js` | which section and which step are marked |

`live.js` takes the difference per band from `charts.js`, so both views use the same colors.

## Contracts and Data

N/A: the CLI, the endpoints, the JSON report (0.5) and the takes kept in the browser do not change.
Takes saved before this change are shown with the new view.

## Audio and Heuristics

N/A: `analysis/` and `recommend/` do not change. The sentences only read the thresholds of the report.

## Security, Rights and Gear

File names keep going through `textContent`. There are no new dependencies, secrets or writes to
the pedal.

## User Experience

| view | states |
|---|---|
| Informe | no report, changes to make, nothing to change, a difference without a reliable change |
| Subir | nothing chosen, one side missing, ready, analyzing, error. The card to listen and the one for the patch stay |
| Iteraciones | no takes, one take, closer, further, goal reached |
| En vivo | the same states; only the colors of the bands and the size of the title change |

Components of the ToneMatch design system: Topbar, Suggestion, DiffCurve, BandDiff, Meter, Profile,
EffectRow, Warning, FileRow, DropZone, Evolution, BandMatrix, Card and Button, with their tokens. The
tokens `mine-dim`, `ref-surface`, `ref-band`, `ref-band-key`, `disabled-text`, `ok-text` and `ok-line`
enter `app.css` with this change.

What the drawing did not include:

- **En vivo** is a section, because it is another way of comparing and not a step after Subir.
- **Listening and the range** (F0008) replace the folded "Usar solo un fragmento".
- **Your patch and the sheet** (F0013) stay in Subir, and saving to the sheet goes under the changes.
- **Warnings** go before the changes, because they can make them less reliable.

## Decisions

| # | decision | discarded alternative | why |
|---|---|---|---|
| 1 | Write the sentences in the browser | add them to the JSON report | they are presentation, and the report would need a new version |
| 2 | Labels of the curve in HTML over the drawing | text inside the SVG | it shrinks with the drawing and cannot be read on a phone |
| 3 | Remove the points of the curve | keep them | the drawing stretches to the width, and they would turn into ellipses. The values stay in its text alternative |
| 4 | The sentence about the bands goes over the difference per band | over the curve, as in the drawing | the curve is centered in another way, so the sentence could contradict it |
| 5 | The last take first in the list | the oldest first | the last one is the one with something left to try |

## Risks / Trade-offs

- [Two other features change the web at the same time] → tokens keep their names, and new classes
  come from the design system.
- [A short bar does not fit its value] → the value goes above the bar.
