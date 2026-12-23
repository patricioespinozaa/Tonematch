# Tasks

## 1. One range per reference

- [x] 1.1 Add `reference_segments` to `service.run_comparison` (R-09); verify with `pytest tests/test_service.py`
- [x] 1.2 Parse and validate `ref_segments` in `web/server.py` (R-09); verify with `pytest tests/web/test_server.py`

## 2. Design

- [x] 2.1 Add `Waveform` and the quiet play button to the ToneMatch design system; verify their previews at 1280 and 390 px

## 3. Listen and select

- [x] 3.1 Write `range.js` with its tests (R-02, R-04, R-07); verify with `pytest tests/web/test_range_js.py`
- [x] 3.2 Draw the waveform and select the range with pointer, keyboard and fields (R-06, R-07, R-08); verify each scenario in the browser
- [x] 3.3 Play, switch, repeat and match the volume (R-01 to R-05); verify each scenario in the browser
- [x] 3.4 Send the range of each file with "Comparar" (R-09); verify the request in the browser
- [x] 3.5 Go through the full flow at 1280 and 390 px (R-10) and note the result in F0008; `pytest` and `ruff` pass

## 4. Close

- [x] 4.1 Update `README.md`, `CHANGELOG.md`, `docs/architecture.md` and F0008; verify that they describe the new card
- [x] 4.2 Run `tonematch evaluate` and check that the result does not change
- [x] 4.3 Run `/code-review high`, resolve the findings and record the outcome in the PR
- [x] 4.4 Archive the change with `openspec archive add-ab-playback --yes`
