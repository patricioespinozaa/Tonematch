# ADR-0001 — Compare audio files before live audio

| field | value |
|---|---|
| **Status** | `accepted` |
| **Date** | 2026-10-30 |
| **Author** | p.bastian.2021@gmail.com |
| **Origin** | initial project conversation, F0001 |

## Context

The goal is to bring the sound of my guitar through the Zoom G1X Four closer to that of a
song. The comparison can happen live (capturing the pedal's output while I play) or from
recorded files.

## Decision

The first version works only with files: one recording of mine and one or more references
already recorded. Live mode is left for later and will reuse the same analysis.

## Alternatives considered

| alternative | for | against |
|---|---|---|
| Files (chosen) | simple, reproducible, testable, no audio drivers | slower cycle: record, save, compare |
| Live | immediate response when turning knobs | latency, drivers per operating system, hard to test |

## Consequences

- **Positive:** the core (`analysis/`, `recommend/`) does not depend on how the audio
  arrives; live mode will only have to deliver NumPy arrays.
- **Negative:** each iteration requires recording again.
- **What to update:** nothing else for now.
