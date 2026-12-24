# Design

## Context

`service.py` profiles a separated guitar as if it were an isolated one. `compare` and `recommend`
already handle uncertainty per band: a band with a large sigma weighs little in the fit.

## Goals / Non-Goals

**Goals:** no Bass suggestion that the separation caused; keep the ones that can be measured; say
when Bass cannot be judged.

**Non-Goals:** correcting the curve, changing the fit or its thresholds.

## Architecture

- `analysis/separated.py` measures the extra uncertainty from two arrays. It reads no files and
  imports nothing outside `analysis/`.
- `analysis/compare.py` combines it with the other uncertainties and says if the low end is masked.
- `recommend/engine.py` adds the note and lowers the confidence of Bass. The fit does not change.
- `service.py` passes the song, which it already reads to measure its level.

## Contracts and Data

- `service.compare_arrays(..., mix=None)`: with a mix, the references are guitars separated from it.
- **JSON report:** same shape and version. The note goes in `notes`.
- **Cache:** it does not change; guitars already separated are still valid.

## Decisions

| # | decision | discarded alternative | why |
|---|---|---|---|
| 1 | Uncertainty from the measured level of the rest of the song | a fixed uncertainty for the low bands | a fixed one also hides Bass changes where the guitar is alone in the low end |
| 2 | All the bands, not only the low ones | only below 250 Hz | the cause is the same, and it also removes other false EQ changes |
| 3 | Raise the uncertainty | correct the level | the loss varies too much between songs with the same levels |
| 4 | Difference of powers | subtract the guitar from the song | it does not need both to be aligned to the sample |
| 5 | Median over the references, like the curve | divide by their number, like the noise | the model errs in the same direction in every song |

## Audio and Heuristics

`sigma = |10·log10(1 − LEAK · rest / guitar)|` per band, up to 30 dB, added in quadrature to the
noise of the measurement. `LEAK` is 0.02. With several references it is their median. The measurements are in B0003.

## Security, Rights and Gear

N/A: no secrets, network or pedal. The test audio is rendered from a soundfont and is not stored.

## Risks / Trade-offs

| risk | mitigation |
|---|---|
| A real Bass change is not suggested if the bass covers the guitar | the note says so, and `song_bass_down_masked` records the limit |
| `LEAK` was measured with one model and sampled instruments | checked with mixes that were not used to choose it; a real recording is still pending |
