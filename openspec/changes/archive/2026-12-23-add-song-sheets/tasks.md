# Tasks

## 1. Format and shape validation

- [x] 1.1 Create `songs/model.py` with the dataclasses and errors with a field path (R-01, R-05, R-07); verify with `pytest tests/songs/test_model.py`
- [x] 1.2 Validate the tuning with equivalent sharps and flats (R-08); verify with `test_flats_and_sharps_are_equivalent`
- [x] 1.3 Reject unknown fields at every level (R-09); verify with `test_unknown_field_is_error`

## 2. Files and commands

- [x] 2.1 Create `songs/io.py` and `songs/template.json`, with a configurable folder (R-02, R-10); verify with `pytest tests/songs/test_io.py`
- [x] 2.2 Create `songs/render.py` (R-04); verify with `test_show_renders_each_patch_in_chain_order`
- [x] 2.3 Add `song new`, `list`, `show` and `validate` through `service.py` (R-02 to R-05); verify the exit codes with `test_song_commands_exit_codes`
- [x] 2.4 Document the commands in `README.md` and the module in `docs/architecture.md`; verify that each README command runs exactly as written

## 3. Assembly rules

- [x] 3.1 Take the role of each block from the F0002 catalog (R-06); verify with a rule test per role and the unknown block
- [x] 3.2 Create `songs/lint.py` with L-01 to L-05 (R-06); verify one test that triggers each rule and one that does not in `tests/songs/test_lint.py`
- [x] 3.3 Add `lint_ignore` with a required reason (R-12); verify with `test_lint_ignore_requires_reason`
- [x] 3.4 Add the L-06 delay suggestion (R-13); verify with a test at 120 BPM (500 and 250 ms)
- [x] 3.5 Check parameter names and values against the catalog, L-07 (R-14); verify one test that triggers it and one that does not

## 4. Example sheets and integration

- [x] 4.1 Write the six R0002 sheets in `examples/songs/`; verify with `test_examples_validate` that they pass without errors or unjustified warnings
- [x] 4.2 Check that `pyproject.toml` adds no dependencies (R-11) and that `pytest` and `ruff` pass

## Workflow follow-up

- The musician times the creation of a sheet for a new song (target: 15 minutes or less) and notes it in F0011.
- Archive with `openspec archive add-song-sheets` and complete sections 16 and 17 of F0011.
