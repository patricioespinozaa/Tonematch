# Proposal

Fix document: [B0003](../../../../docs/fixes/B0003-false-bass-separated.md). It changes a requirement
of [F0003](../../../../docs/features/F0003-separar-guitarra.md).

## Why

With `compare --mix`, the report suggests Bass changes that come from the separation and not from
the tone. Demucs gives part of the low end of the guitar to the bass, or the other way round.

## What Changes

- The uncertainty of each band of a separated guitar grows with how much louder the rest of the song
  is there. Suggestions that depend on those bands need more evidence.
- When the low end is too uncertain, a note says that Bass cannot be judged, and a Bass change that
  is still suggested has low confidence.
- `tonematch evaluate` has cases of separated guitars.

**Out of scope**

- Recovering the low end that the separation lost.
- Other false suggestions with separated guitars, such as a delay.
- Views: none are added or changed.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `guitar-separation`: a separated guitar no longer gives the same report as an isolated one.

## Impact

- **New code:** `analysis/separated.py`.
- **Modified code:** `analysis/compare.py`, `recommend/engine.py`, `service.py`, `evaluation/`.
- **JSON report:** same shape and version. `curve.sigma_db` and the band thresholds can be larger.
- **Dependencies:** none.
