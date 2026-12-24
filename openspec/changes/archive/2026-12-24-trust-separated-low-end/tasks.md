# Tasks

## 1. Uncertainty of a separated guitar

- [x] 1.1 Add evaluation cases that fail before the fix (R-10); verify with `tonematch evaluate`
- [x] 1.2 Create `analysis/separated.py` (R-10); verify with `pytest tests/analysis/test_separated.py`
- [x] 1.3 Use it in `compare` and `service.py`, and add the note (R-03, R-10, R-11); verify with `test_bass_covered_by_a_song_is_never_certain` and `test_bass_lost_in_the_separation_is_not_suggested`
- [x] 1.4 Check with real Demucs weights and mixes that were not used to choose the constant; results in B0003

## 2. Documentation

- [x] 2.1 Update B0003, F0003, F0009 §11, `README.md`, `CHANGELOG.md` and `docs/architecture.md`
- [x] 2.2 Run code-review at high and archive the change
