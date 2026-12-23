# Proposal

Feature record: [F0006](../../../docs/features/F0006-modo-en-vivo.md).

## Why

Checking a change on the pedal takes too long: record a take, export it, upload it and compare.
The ear forgets the previous sound in the meantime, so people move several knobs at once and
stop knowing which one helped.

## What Changes

- An "En vivo" view in the web interface listens to the audio input and compares the last seconds
  played with the references, every two seconds.
- After moving a knob, one button starts a clean comparison and keeps the previous distance next
  to the new one.
- The live comparison can be opened as a full report and becomes one more take.

**Out of scope**

- Live mode in the terminal. It needs an audio library, and the browser already has one.
- Learning the calibration from live updates.
- Playing the reference at the same time.
- Low latency monitoring: the guitar is heard through the pedal or the audio interface.

## Capabilities

### New Capabilities

- `live-mode`: compare while playing.

### Modified Capabilities

None.

## Impact

- **New code:** `web/live.py`, `js/live.js`, `js/live-worklet.js`, `js/target.js`.
- **Modified code:** `service.py`, `audio/io.py`, `analysis/features.py` (`active_seconds`),
  `web/server.py` and the upload and report views, which now share code with the new one.
- **Dependencies:** none. The measurements and the suggestions do not change.
