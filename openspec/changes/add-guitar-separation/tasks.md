# Tasks

## 1. Separation and cache

- [x] 1.1 Create `separation/cache.py` (R-05, R-06); verify with `pytest tests/separation/test_cache.py`
- [x] 1.2 Create `separation/demucs.py` with a lazy import and Spanish errors (R-07, R-08); verify with `pytest tests/separation/test_demucs.py`
- [x] 1.3 Require `demucs>=4.1` in the `separate` extra and declare the layer; verify with `pytest tests/test_architecture.py`

## 2. Service and commands

- [x] 2.1 Add `separate_song` and `song_paths` to `service.py` (R-03, R-04, R-07); verify with `pytest tests/test_service.py`
- [x] 2.2 Add `tonematch separate` and `compare --song` (R-01 to R-04); verify with `pytest tests/test_cli.py`
- [x] 2.3 Check that `pytest`, `ruff` and `tonematch evaluate` pass

## 3. Real model

- [x] 3.1 Run the adapter against the real Demucs 4.1 API; verify that it returns a stereo guitar track
- [ ] 3.2 Separate a synthetic mix with the real weights; verify the second run uses the cache and record the bias in F0003

## 4. Close

- [x] 4.1 Update `README.md`, `docs/architecture.md`, `CLAUDE.md`, `CHANGELOG.md` and the indexes
- [ ] 4.2 Run `/code-review high` and resolve the findings
- [ ] 4.3 Archive the change and complete the outcome of F0003
