# Tasks

## 1. Request

- [x] 1.1 Pick the fields, choose the starting patch and write the prompt and schema in `advise/request.py` (R-02, R-05); verify with `pytest tests/advise/test_request.py`
- [x] 1.2 Send it with the SDK in `advise/client.py` (R-04, R-09); verify with `pytest tests/advise/test_client.py`, which runs the real SDK against a local server

## 2. Reply

- [x] 2.1 Check each step in `advise/check.py` (R-06, R-07); verify with `pytest tests/advise/test_check.py`
- [x] 2.2 Write the plan and the preview in `advise/render.py` (R-03, R-08); verify with `pytest tests/advise/test_render.py`

## 3. Command

- [x] 3.1 Add `advise` to `cli.py` through `service.py` (R-01, R-03, R-04); verify with `test_advise_without_network` and `test_advise_with_a_simulated_reply`
- [x] 3.2 Declare the layer in `tests/test_architecture.py`; verify that `pytest` and `ruff` pass

## 4. Close

- [x] 4.1 Update `README.md`, `CHANGELOG.md`, `docs/` and `CLAUDE.md`, and add ADR-0006; verify that the README commands run
- [ ] 4.2 Run `/code-review high` and resolve the findings

## Workflow follow-up

- With a key, the player asks for advice on three real reports and notes in F0004 the discarded steps, the tokens and whether the plan helped.
- Archive after `add-song-sheets`, with `openspec archive add-llm-advice`.
