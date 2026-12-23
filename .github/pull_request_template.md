<!-- Workflow: docs/workflow.md. Open the PR as a draft until the code review is done.
     Do not link to Claude, its sessions or its artifacts.
     Title: <type>(<scope>): <summary>, e.g. feat(F0011): add song sheets -->

## Summary

<!-- What changes for the user, and why. -->

## Traceability

<!-- Keep the lines that apply and delete the rest. CI reads the bold labels. -->

- **Issue:** <!-- "Closes #12", or "Part of #12" if more PRs follow -->
- **Spec:** <!-- link to the OpenSpec change or the docs/fixes/ document -->
- **No spec:** <!-- only if there is none: the reason -->
- **Design system:** <!-- only if web/static/ changes: components and tokens used -->
- **Code review:** <!-- level and outcome, e.g. "high, 3 findings: 3 fixed". The review itself is posted on this PR -->

## Verification

<!-- What you ran and its result. Tick only what you did. -->

- [ ] `ruff check . && ruff format --check .`
- [ ] `pytest`
- [ ] `tonematch evaluate`
- [ ] `openspec validate --all --strict`
- [ ] Views checked at 1280 px and 390 px (only if `web/static/` changes)
- [ ] Documentation and `CHANGELOG.md` updated

## Notes for the reviewer

<!-- Risks, rejected findings, follow-up work. -->
