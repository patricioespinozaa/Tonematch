# Tasks

## 1. Model

- [x] 1.1 Serve Three.js from the allowlist (R-10); verify its hash with `pytest tests/web/test_guitar.py`
- [x] 1.2 Place strings and frets from the published measurements (R-07, R-09); verify with `tests/web/guitar.test.mjs`
- [x] 1.3 Build the guitar with code; verify that its owner recognizes it

## 2. Practice view

- [x] 2.1 Light up the held, struck and next notes (R-07, R-08); verify by hand with the example tab
- [x] 2.2 Add the selector, the preference and the 2D fallback (R-10); verify in Chromium with and without WebGL
- [x] 2.3 Say which frets are missing (R-09); verify with a tab that uses fret 24
- [x] 2.4 Check at 1280 and 390 px that there is no horizontal scrolling, that the measure stays in view and that a paused tab draws nothing (R-11)

## 3. Close

- [x] 3.1 Update F0014, ADR-0007, `docs/architecture.md`, `docs/README.md` and `CHANGELOG.md`; `pytest` and `ruff` pass
- [ ] 3.2 Run code-review at high, resolve its findings and archive the change
