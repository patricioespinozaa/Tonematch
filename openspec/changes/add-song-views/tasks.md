# Tasks

## 1. Sheets on the server

- [x] 1.1 Read a sheet from text, give its version and name a file after a title (R-06, R-07); verify with `pytest tests/songs/test_io.py`
- [x] 1.2 Add `open_song`, `add_song` and `edit_song` (R-06, R-07); verify with `pytest tests/web/test_songs.py`
- [x] 1.3 Expose the role of a block (R-03); verify with `pytest tests/songs/test_lint.py`
- [x] 1.4 Add the endpoints and the JSON of the view (R-01 to R-04, R-06, R-07, R-09); verify with `pytest tests/web/test_songs.py`

## 2. Views

- [x] 2.1 Route views with a parameter and add "Canciones" (R-01, R-02, R-06); verify with `tests/web/test_sheets_js.py` and by hand
- [x] 2.2 Add "Ficha" (R-02 to R-04); verify with `tests/web/test_sheets_js.py` and by hand
- [x] 2.3 Add the editor with drafts (R-07, R-08); verify by hand: error, conflict, leave and come back
- [x] 2.4 Start a comparison from the patch on screen with current values (R-05); verify by hand
- [x] 2.5 Check both views at 1280 px and 390 px

## 3. Close

- [x] 3.1 Update `README.md`, `CHANGELOG.md`, `docs/architecture.md` and the feature record
- [ ] 3.2 Run `code-review` at `high`, resolve the findings and archive the change
