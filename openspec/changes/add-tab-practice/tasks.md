# Tasks

## 1. Format and validator

- [ ] 1.1 Create `tabs/schema.py` with errors by field path (R-01, R-02); verify with `pytest tests/tabs/test_schema.py`
- [ ] 1.2 Add `tonematch tab validate` through `service.py` (R-02); verify the exit codes in `tests/test_cli.py`
- [ ] 1.3 Create two made-up tabs, the cases in `examples/tabs/invalid/` and the transcription guide (R-15); verify with `test_examples_validate` and `test_invalid_examples_report_expected_errors`

## 2. View and drawing

- [ ] 2.1 Serve `practice.js` from the allowlist and add the Practicar tab; verify with `test_practice_asset_is_served`
- [ ] 2.2 Load and validate the tab in the browser, with its errors (R-03, R-13); verify in the network panel that it is not sent and that a title with HTML shows as text
- [ ] 2.3 Draw sections, notes, techniques and count in SVG (R-04, R-06); verify the two example tabs at 1280 and 390 px
- [ ] 2.4 Add the track selector (R-11); verify with the two-track example tab

## 3. Playback and controls

- [ ] 3.1 Schedule click and tones with the Web Audio clock and move the cursor (R-05); verify the scenario of the 2/4 measure at another tempo
- [ ] 3.2 Add the tempo and the separate sounds (R-09, R-10); verify the 40 and 200 limits and the count-in with the click off
- [ ] 3.3 Add looping, navigation, click and shortcuts (R-07, R-08, R-12); verify each scenario of `specs/tab-practice/spec.md` by hand
- [ ] 3.4 Update rule 2 of `CLAUDE.md` and `docs/architecture.md`; verify that they describe the new view

## 4. Integration

- [ ] 4.1 Go through the full flow at 1280 and 390 px, with 44 px controls and AA contrast (R-14), and note the result in F0012
- [ ] 4.2 Check that `pyproject.toml` adds no dependencies and that `pytest` and `ruff` pass

## Workflow follow-up

- Archive with `openspec archive add-tab-practice` and complete sections 16 and 17 of F0012.
