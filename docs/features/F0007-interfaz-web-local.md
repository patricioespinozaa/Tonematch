# F0007 — Local web interface: upload files, see the report and iterate

| field | value |
|---|---|
| **Status** | `implemented` (v0.2.0) |
| **Type** | feature |
| **Author** | p.bastian.2021@gmail.com |
| **Reviewer** | self-review |
| **Created** | 2026-10-30 |
| **Last updated** | 2026-10-30 |
| **Document version** | 1.0 |
| **Module** | CLI · web · cross-cutting |
| **OpenSpec change** | N/A |
| **Issue** | — |
| **Branch / PR** | — |
| **Related** | F0001 (the analysis it shows), design "tonematch — vistas" (Claude Design canvas), `docs/architecture.md` |

## 0. Summary

`tonematch serve` opens a local page in the browser where you choose your recording and the
references from your computer, press "Comparar" and see which knobs to move, charts of the
differences and how you improve take after take. Nothing leaves your computer.

The names of the views and the messages are quoted in Spanish, as the user sees them: Subir
(upload), Informe (report), Iteraciones (iterations), Comparar (compare), Aplicado (applied).

## 1. Context and problem

- **Problem:** the F0001 CLI works, but typing paths and reading Markdown tables is awkward for the
  record → compare → adjust cycle.
- **Current state:** only `tonematch compare` on the console.
- **Evidence:** user request; four-view design approved in the "tonematch — vistas" canvas.

## 2. Goal and success metrics

When it is done, the musician can compare files from the browser without using the terminal (except
to start `tonematch serve`) and see the report and its evolution, without an internet connection.

| metric | current value | target | how it is measured |
|---|---|---|---|
| Clicks from opening the page to seeing the report | — | ≤ 3 (choose, choose, compare) | manual test |
| New dependencies | — | 0 | `pyproject.toml` |
| Works at 390 px wide without horizontal scrolling | — | yes | browser test (see §15) |

## 3. Users

| user | what they need | what changes for them |
|---|---|---|
| Musician | to compare without typing commands or paths | chooses files with the picker or by dragging them |
| Contributor | to touch the UI without a frontend toolchain | plain HTML, CSS and JS, no build |

## 4. Scope

### 4.1 Included

- `tonematch serve [--port] [--no-browser]` command, only on `127.0.0.1`.
- **Subir** view: picker and drag and drop, one own recording and one or more references, optional
  range per side, button disabled until nothing is missing, progress and errors.
- **Informe** view: KPIs, ordered suggestions with "Aplicado", difference per band (diverging chart
  with a threshold zone), frequency profile, saturation/brightness/dynamics meters, JSON download,
  "no changes" state.
- **Iteraciones** view: mean difference per take with a target (half of the first one), suggestions
  of each take and a table of bands per take. History in the browser, grouped by set of references.
- `service.py`: use case shared by CLI and web.

### 4.2 Out of scope

- Recording from the browser (microphone / interface): it still works with files (ADR-0001).
- Separating the guitar from the mix (F0003).
- Accounts, a public server or access from another machine on the network.
- Storing the history on the server or syncing it between devices.

### 4.3 Later (backlog)

- Playing both audios on the page (A/B) with a waveform and selecting the range by dragging.
- G1X Four parameter names in the suggestions (F0002).
- Exporting the history.

## 5. Requirements

| ID | requirement | type | priority |
|---|---|---|---|
| R-01 | `tonematch serve` MUST serve the interface at `http://127.0.0.1:<port>/` and open the browser unless `--no-browser`. | functional | Must |
| R-02 | The user MUST be able to choose their recording (1) and references (≥ 1) from their computer, with the picker or by dragging. | functional | Must |
| R-03 | "Comparar" MUST be disabled and explain what is missing while files are missing. | functional | Must |
| R-04 | `POST /api/compare` MUST return the JSON report (v0.2) or a 400 with a readable `detail` that names the affected file. | functional | Must |
| R-05 | The report MUST show ordered suggestions, difference per band with a threshold, profile per band, and saturation, brightness and dynamics meters. | functional | Must |
| R-06 | Without suggestions, the "your tone is already similar" state MUST be shown. | functional | Must |
| R-07 | Each comparison MUST be saved as a take in the browser; the Iteraciones view shows the takes with the same references. | functional | Should |
| R-08 | The user MUST be able to download the JSON report. | functional | Should |
| R-09 | The server MUST NOT listen outside `127.0.0.1` or keep the audio after responding. | non-functional | Must |
| R-10 | Only WAV/FLAC/OGG/MP3 are accepted, up to 200 MB per comparison. | non-functional | Must |
| R-11 | No new Python dependencies or frontend build. | non-functional | Should |
| R-12 | Usable at 390 px wide, controls of ≥ 44 px, AA contrast. | non-functional | Should |

## 6. Scenarios and acceptance criteria

```
R-03 · Scenario: the reference is missing
  GIVEN I chose only my recording
  WHEN  I look at the action bar
  THEN  "Comparar" is disabled and says "Falta al menos una referencia"

R-04 · Scenario: correct comparison with two references
  GIVEN my recording and two valid references
  WHEN  I press Comparar
  THEN  I get 200, report_version "0.2", sources with the original names
        and the Informe view opens

R-04 · Scenario: silent recording
  GIVEN a recording of zeros
  WHEN  I compare
  THEN  I get 400 with a detail that starts with "mia.wav:" and mentions silence,
        and the Subir view shows the error

R-04 · Scenario: unsupported format
  GIVEN a .txt file as the recording
  WHEN  I compare
  THEN  I get 400 with "formato no admitido"

R-04 · Scenario: inverted range
  GIVEN start 5 and end 2
  WHEN  I compare
  THEN  I get 400 "El fin del fragmento debe ser mayor que el inicio."

R-06 · Scenario: similar tones
  GIVEN a report without suggestions
  WHEN  it is shown
  THEN  "Tu tono ya se parece a la referencia" appears instead of the list

R-07 · Scenario: second take
  GIVEN a previous comparison with the same references
  WHEN  I compare a new take
  THEN  Iteraciones shows 2 bars, the target line and the table with 2 columns

R-09 · Scenario: path outside the interface
  GIVEN the server running
  WHEN  I request /../pyproject.toml
  THEN  I get 404
```

## 7. Solution design

```
browser (index.html + app.js)
   │  FormData: mine, reference×N, start, end, ref_start, ref_end
   ▼
web/server.py  POST /api/compare
   ├─ parse_multipart()        (email.parser, stdlib)
   ├─ files → temporary folder (deleted on response)
   ├─ service.run_comparison()  ← same use case as the CLI
   └─ report.to_dict()          → JSON v0.2
   ▼
app.js: renderReport() / saveTake() → localStorage → renderIterations()
```

- The views are sections of a single page, navigated with `#subir`, `#informe`, `#iteraciones`.
- Charts are `div` elements with CSS (no library), following the canvas.
- The history lives in `localStorage` (`tonematch.history.v1`), grouped by the sorted list of
  reference names.
- There is no asynchronous work: one request per comparison (≈ 1 s for 30 s of audio). The step
  progress is indicative.

## 8. Contracts and data

### 8.1 Interface

| method and path | request | response | errors (`detail`) | consumer |
|---|---|---|---|---|
| `GET /` · `/app.js` · `/app.css` | — | static files | 404 "No encontrado." | browser |
| `GET /api/health` | — | `{"status":"ok","version"}` | — | diagnostics |
| `POST /api/compare` | multipart: `mine` (1 file), `reference` (≥ 1), `start`, `end`, `ref_start`, `ref_end` (optional, seconds; accepts a comma) | JSON report v0.2 | 400: "Falta tu grabación.", "Falta al menos una referencia.", "<file>: formato no admitido…", "<file>: …silencio…", "El fin del fragmento…"; 413: "…200 MB…"; 500: "Error inesperado…" | `app.js` |
| `tonematch serve [--port N] [--no-browser]` | — | server in the foreground | code 2 if the port is taken | musician |

### 8.2 Data formats

| structure | change | version | compatibility |
|---|---|---|---|
| JSON report | adds `summary` (`mean_abs_db`, `band_threshold_db`, `suggestion_count`, `first_control`) | 0.1 → 0.2 | only adds fields; 0.1 readers still work |
| `reason` texts | decimal comma and readable band name | — | changes the text, not the shape |
| Browser history | new: `refKey`, `references`, `mine`, `at`, `mean_abs_db`, `band_db`, `threshold`, `suggestions` | `tonematch.history.v1` | — |

### 8.3 Inputs and outputs

| input or output | location | format | volume |
|---|---|---|---|
| Uploaded audio | the system's temporary folder, deleted on response | WAV/FLAC/OGG/MP3 | ≤ 200 MB per request |
| Report | HTTP response; optional download | JSON | < 10 KB |
| History | the browser's `localStorage` | JSON | ≤ 200 takes |

## 9. Interface and user experience

- **Reference design:** "tonematch — vistas" canvas (Subir, Informe, Iteraciones, States). Blue =
  your recording, amber = reference; the markers also differ in shape (circle / square).
- **States:** no files (disabled button + what is missing) · processing (steps + bar) · error (card
  with the `detail` and what to check) · success · no changes · empty report · empty iterations.
- **Messages:** no connection to the server → "¿Sigue abierta la terminal con `tonematch serve`?"
  (is the terminal still open).
- **Accessibility:** real inputs with a `label`, real buttons, `aria-label` with the values on
  charts, visible focus, targets ≥ 44 px.

## 10. Decisions

| # | decision | discarded alternative | why | who / when |
|---|---|---|---|---|
| 1 | Server with the stdlib's `http.server` | FastAPI / Flask | zero new dependencies; enough for one local user | author, 2026-10-30 |
| 2 | Plain HTML/CSS/JS, no framework or build | React + Vite | 3 files, no toolchain; easy to modify | author, 2026-10-30 |
| 3 | History in `localStorage` | file on the server | no state on the server; private per browser | author, 2026-10-30 |
| 4 | Only `127.0.0.1` | listen on the local network | personal tool; avoids exposing an upload endpoint | author, 2026-10-30 |
| 5 | Use case in `service.py`, shared with the CLI | duplicate the orchestration | a single source of truth | author, 2026-10-30 |
| 6 | Charts with `div` | charting library | matches the canvas and needs no network | author, 2026-10-30 |

## 11. AI / ML and audio heuristics

N/A: it shows what F0001 computes. The meter scales (saturation 3·10⁻⁴…0.3 log, brightness
200 Hz…4 kHz log, crest 3…20 dB) are indicative and will be recalibrated along with F0001 §11.

## 12. Security, rights and gear

- The server listens only on `127.0.0.1`; audio is written to a temporary folder with sanitized
  names and deleted when done.
- Static paths come from an allowlist (`STATIC_FILES`): there is no disk access by URL.
- Limit of 200 MB per request; allowed extensions come from an allowlist.
- The only external request is the Google Fonts stylesheet (optional; without a network the system
  fonts are used). No audio or report leaves the computer.
- File names are inserted with `textContent`, never as HTML.

## 13. Risks, dependencies and open questions

| risk | impact | mitigation |
|---|---|---|
| Large files (a full song in WAV) take long to upload and analyze | medium | recommend trimming; 200 MB limit |
| MP3 depends on the installed libsndfile version | medium | clear message; recommend WAV/FLAC |
| The history is lost when browser data is cleared | low | JSON download button |
| Port 8765 is taken | low | `--port` and a message with a suggestion |

**Open questions:**

1. Add A/B playback and range selection on the waveform? — author (backlog).

## 14. Implementation plan

| # | task | requirement(s) | estimate | actual |
|---|---|---|---|---|
| 1 | View design in Claude Design | R-05, R-06, R-07 | 0.5 d | 0.5 d |
| 2 | `service.py` and the CLI on top of it | — | 0.25 d | 0.25 d |
| 3 | Report v0.2 (`summary`) | R-04 | 0.25 d | 0.25 d |
| 4 | Server and API | R-01, R-04, R-09, R-10 | 0.5 d | 0.5 d |
| 5 | Interface: Subir | R-02, R-03 | 0.5 d | 0.5 d |
| 6 | Interface: Informe | R-05, R-06, R-08 | 0.5 d | 0.5 d |
| 7 | Interface: Iteraciones | R-07 | 0.5 d | 0.5 d |
| 8 | Tests and browser check (desktop and mobile) | all | 0.5 d | 0.5 d |

## 15. Tests

| scenario | test | type | file |
|---|---|---|---|
| R-01 static files | `test_index_and_assets_are_served` | integration | `tests/web/test_server.py` |
| R-09 external path | `test_unknown_path_is_404` | integration | `tests/web/test_server.py` |
| R-04 success | `test_compare_returns_report_with_summary` | integration | `tests/web/test_server.py` |
| R-04 no reference | `test_missing_reference_is_400` | integration | `tests/web/test_server.py` |
| R-04 silence | `test_silence_reports_file_name_without_internal_prefix` | integration | `tests/web/test_server.py` |
| R-04 format | `test_unsupported_format_is_400` | integration | `tests/web/test_server.py` |
| R-04 range | `test_inverted_segment_is_400` | integration | `tests/web/test_server.py` |
| Use case | `test_run_comparison_*` | unit | `tests/test_service.py` |
| R-02, R-03, R-05, R-07, R-12 | full flow in headless Chrome at 1280 and 390 px (2 takes, error, no horizontal scrolling) | manual | — (2026-10-30, OK) |

## 16. Outcome

- **Delivered:** a local page that opens with `tonematch serve`, where you choose your files, see
  what to change with clear charts and follow your progress between takes. Nothing else needs to be
  installed.
- **Differences from the plan:** the reasons of the suggestions now use a decimal comma and readable
  band names (previously `'presence'`), found in the browser check.
- **Technical debt:** no automatic tests for the JS (there is no frontend test framework); it is
  covered by the documented manual check.
- **Updated docs:** `README.md`, `CLAUDE.md`, `docs/README.md`, `docs/architecture.md`, F0001
  (history).

## 17. History

| date | version | author | change |
|---|---|---|---|
| 2026-10-30 | 0.1 | p.bastian.2021@gmail.com | created from the view design |
| 2026-10-30 | 1.0 | p.bastian.2021@gmail.com | implemented; 24 tests and browser check |
| 2026-10-31 | 1.1 | p.bastian.2021@gmail.com | F0009: difference curve, effects, warnings, confidence, calibration and learning from "Aplicado" |
