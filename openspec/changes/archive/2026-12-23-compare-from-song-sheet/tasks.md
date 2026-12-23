# Tasks

## 1. Compare from a sheet

- [x] 1.1 Turn a patch of a sheet into the patch of `compare` (R-01, R-02); verify with `test_to_patch_uses_catalog_names` and `test_pick_patch`
- [x] 1.2 Add `song` to the report and raise it to 0.5 (R-03); verify with `tests/test_service.py`
- [x] 1.3 Add `--song` and `--song-patch` to `compare` (R-01, R-02); verify with `test_compare_from_a_sheet_and_save_the_applied_change`

## 2. Save what was applied

- [x] 2.1 Create `songs/apply.py` (R-04 to R-07, R-09); verify with `pytest tests/songs/test_apply.py`
- [x] 2.2 Save with a backup (R-08); verify with `test_save_keeps_a_backup_and_the_layout`
- [x] 2.3 Add `song apply` (R-04, R-09); verify with `pytest tests/test_cli.py`

## 3. Web interface

- [x] 3.1 Add the sheet endpoints (R-10 to R-12); verify with `pytest tests/web/test_songs.py`
- [x] 3.2 Add the starting point to the upload view and saving to the report (R-10, R-11); verify by hand at 1280 px and 390 px: choose a sheet, compare, mark, save

## 4. Documentation

- [x] 4.1 Update `README.md`, `CHANGELOG.md` and `docs/architecture.md`; verify that the README commands run as written

## Workflow follow-up

- Archive the change and complete the outcome of F0013.
