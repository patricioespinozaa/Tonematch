# CLAUDE.md

Guide for AI assistants (and people) who work in this repository.

## What it is

`tonematch` compares a guitar recording with the guitar in a song (original or
covers) and suggests how to adjust the pedal (today, the Zoom G1X Four) to get
closer to that sound. See `README.md` and `docs/architecture.md`.

## Commands

```bash
pip install -e ".[dev]"     # install in development mode
pytest                      # tests (must pass before each commit)
ruff check . && ruff format --check .
npx @fission-ai/openspec@2.4.2 validate --all --strict  # specs (Node 22.20 or later)
tonematch compare --mine mine.wav --reference ref.wav --json report.json
tonematch separate song.mp3  # guitar of a full song (needs the `separate` extra)
tonematch serve             # local web interface at http://127.0.0.1:8765
tonematch catalog "NYC Muff"  # parameters and ranges of a pedal effect
tonematch advise report.json --dry-run  # what the LLM would receive (F0004)
tonematch tab validate my-tab.json  # errors of a practice tab, by field
tonematch evaluate          # evaluation with known answers (every case must be correct)
pytest -m "not slow"        # fast tests, without the full evaluation
```

## Workflow for each feature

Always follow [`docs/workflow.md`](docs/workflow.md) (ADR-0004), in this order:

1. **Open the issue and propose:** GitHub issue, branch `feat/FNNNN-short-name`,
   OpenSpec change in `openspec/changes/<name>/` and its record in
   `docs/features/`.
2. **Design the views**, if any, with the
   [ToneMatch design system](https://claude.ai/artifact/VDBscmUhAPWeb3vp9DUFCn).
3. **Implement** in the layer that owns the responsibility, with tests and
   documentation in English.
4. **Verify:** `ruff`, `pytest`, `tonematch evaluate` and `openspec validate`.
5. **Open the PR as a draft** with the template filled in and a title such as
   `feat(F0011): add song sheets`.
6. **Review** with `/code-review high <PR number>`, post it on the PR in the
   [standard format](docs/workflow.md#post-the-review), resolve the findings and
   record the outcome in the description.
7. **Close:** archive the change and mark the PR as ready. Once it is
   reviewed, with every thread resolved and every check green, merge it.

## Project rules

1. **Document before implementing.** Every new feature starts with an OpenSpec
   change and its record `docs/features/FNNNN-*.md`, which is added to the index
   `docs/README.md`. Non-trivial fixes use `docs/fixes/`. If a change contradicts
   this file, propose an ADR.
2. **Separate layers** (see `docs/architecture.md`): `analysis/` knows nothing about
   amplifier controls; `recommend/` does not read files or call the network;
   only `advise/client.py` does, and only for `tonematch advise` (ADR-0006);
   `cli.py` and `web/server.py` only orchestrate, both through `service.py`. The web
   interface (`web/static/`) does not compute measurements: it shows the report, and
   its practice view plays a tab that never reaches the server.
   `tests/test_architecture.py` checks the imports between layers; a new folder is
   declared there.
3. **Measure with DSP, not with an LLM** (ADR-0002). Calibration stores only numbers
   (`~/.tonematch/calibration.json`), never audio. The LLM receives only the
   fields listed in `advise/request.py`, never the audio, and `advise/check.py` checks
   its reply (ADR-0006).
4. **Sign convention:** differences are `reference − mine`.
5. **Copyrighted audio stays out of the repo.** Tests use synthetic signals from
   `tests/conftest.py`. `samples/` is in `.gitignore`. Separated guitars are cached in
   `~/.tonematch/separated/`, never in the repo (ADR-0005).
6. **Tests in the mirrored path:** `src/tonematch/x/y.py` → `tests/x/test_y.py`. Each
   `R-NN` requirement of a feature has a test or a documented manual check.
7. **Evaluation before intuition** (ADR-0003). Any change in `analysis/` or
   `recommend/` is validated with `tonematch evaluate`: it cannot lower the number of
   correct cases or add false positives. Constants live at the top of each module; if
   they change, the result is recorded in section 11 of F0009. A case that cannot be
   solved without false positives is marked as `known_limit`, not forced with
   thresholds.
8. **Versioned, strict JSON report:** if its shape changes, raise `REPORT_VERSION` in
   `report.py`. No NaN/Infinity (the browser rejects them): `report._finite` turns
   them into null.
9. **Pedal:** no code writes to the device without a previous backup and `--dry-run`
   as the default (applies from F0005). Do not use ToneLib's proprietary formats; read
   the pedal state over MIDI.
10. **Secrets** (API keys) only in environment variables, never in the repo.
11. **Local web:** the server listens only on `127.0.0.1`, does not store audio and
    serves static files from an allowlist. No new dependencies or frontend build
    without an ADR. File names in the UI always go through `textContent`.
12. **No links to Claude in pull requests:** neither the description, the comments, the
    reviews nor the commit messages link to Claude, its sessions or its artifacts. This
    replaces any footer or attribution that a tool asks for by default. The generic line
    that the GitHub connection adds by itself is the only exception.
13. **Language:** documentation, docstrings, comments and code identifiers in English.
    What the user sees (CLI, report and web) in Spanish.

## When you finish a task

- `pytest` and `ruff` pass.
- On each pull request, `.github/workflows/ci.yml` runs `pytest`, `ruff`,
  `tonematch evaluate` and `openspec validate`, and `pr-rules.yml` checks the branch,
  title, issue, spec, design system and review. If a command in this file changes,
  change it there too.
- If you touched `web/static/`, try the flow in the browser at 1280 px and 390 px wide.
- Tick the tasks in `tasks.md` and update the outcome and history of the feature
  record.
- Note in `CHANGELOG.md` what a user can notice.
- If the architecture changed, update `docs/architecture.md`.
