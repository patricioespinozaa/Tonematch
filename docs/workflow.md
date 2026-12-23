# Feature workflow

Every feature follows these steps, whether a person or an AI assistant builds
it. [ADR-0004](adr/ADR-0004-feature-workflow.md) records why. `CLAUDE.md` holds
the project rules and takes priority over this page.

| step | output | checked by |
|---|---|---|
| 0. Open the issue | issue and branch | `PR rules` |
| 1. Propose | OpenSpec change and feature record | `OpenSpec`, `PR rules` |
| 2. Design the views, if any | views built from the design system | `PR rules`, review |
| 3. Implement | code in the right layer, tests, docs | `Pruebas`, review |
| 4. Verify | clean local run | `Pruebas`, `Ruff`, `Evaluación`, `OpenSpec` |
| 5. Open a draft PR | PR with the template filled in | review |
| 6. Review | `code-review` at `high`, findings resolved | `PR rules` |
| 7. Close | archived change, PR ready to merge | `PR rules` |

## 0. Open the issue

Every feature, bug and research question has a
[GitHub issue](https://github.com/patricioespinozaa/Tonematch/issues) before work
starts. Use the matching form.

- **Title:** the ID and a short summary, such as `F0011: Song sheets`. Take the
  next free number from the [index](README.md) and reserve it there.
- The issue says what is needed and why. The design goes in the OpenSpec change.
- Link the issue from the feature record or fix document, and the other way
  round.

Then create the branch from `main`:

| work | branch | example |
|---|---|---|
| feature | `feat/<ID>-<short-name>` | `feat/F0011-song-sheets` |
| bug fix | `fix/<ID>-<short-name>` | `fix/B0002-false-delay` |
| documents, research, ADRs | `docs/<short-name>` | `docs/R0001-sysex` |
| the rest | `refactor/`, `perf/`, `test/`, `ci/` or `chore/` | `chore/update-ruff` |

Use lowercase and hyphens after the ID. Only features must have an ID. Some
Claude Code sessions can push only to a `claude/…` branch, so `PR rules` accepts
those too.

Commit messages use the same format as PR titles (step 5).

## 1. Propose

1. Create the change. Use a short verb-first name, such as `add-song-sheets`:

   ```bash
   npx @fission-ai/openspec@2.4.2 new change <name>
   ```

2. Write `proposal.md`, `specs/`, `design.md` and `tasks.md`.
   [`openspec/config.yaml`](../openspec/config.yaml) holds the writing rules.
3. Create the feature record from
   [`features/_TEMPLATE.md`](features/_TEMPLATE.md) and add it to the
   [index](README.md). The record links to the change and does not repeat it.
4. Validate:

   ```bash
   npx @fission-ai/openspec@2.4.2 validate --all --strict
   ```

A small feature can ship its proposal and code in one PR. Send the proposal in
its own PR when the scope is still open to discussion.

**Bug fixes** use a document in `docs/fixes/` instead of an OpenSpec change. If
the fix changes a requirement, it needs a change too. Trivial fixes and
refactors that keep behavior need neither: state the reason in the PR.

## 2. Design the views

Skip this step if the feature adds or changes nothing in `web/static/`.

- Start from the [ToneMatch design system](https://claude.ai/artifact/VDBscmUhAPWeb3vp9DUFCn).
  The link is private to the project owner. Contributors without access can use
  the tokens in `web/static/app.css` and ask for a design check in the PR.
- Reuse its tokens and components. Do not hardcode a color, size or font that
  has a token.
- If a component is missing, add it to the design system first, then to the code.
- List the views, their states (empty, loading, error, success) and the
  components they use under "User Experience" in `design.md`.
- Check each view at 1280 px and 390 px wide.

## 3. Implement

Follow `tasks.md` in order and tick each box when its check passes.

**Structure**

- Put code in the package that owns the responsibility. The table in
  [`architecture.md`](architecture.md#modules) says what each one must not do.
- `tests/test_architecture.py` enforces which packages can import each other. A
  new package must be added there and to `architecture.md`.
- `cli.py` and `web/server.py` parse input, call `service.py` and present the
  result. They contain no analysis or decision logic.
- Split a module when it takes on a second responsibility, not at a line count.
- Tests mirror the source path: `src/tonematch/x/y.py` → `tests/x/test_y.py`.

**Documentation**

- Write documents, docstrings and code comments in English. Text the user
  sees in the CLI, the report and the web stays in Spanish.
- Give each new module a docstring that states its responsibility, and each
  public function one that covers what its signature does not say: units, sign
  conventions, errors.
- Add a line to [`CHANGELOG.md`](../CHANGELOG.md), under "Unreleased", for each
  change a user can notice.
- Update `README.md` if usage changes, and `architecture.md` if a module or data
  flow changes.

## 4. Verify

```bash
ruff check . && ruff format --check .
pytest
tonematch evaluate
npx @fission-ai/openspec@2.4.2 validate --all --strict
```

CI runs the same commands on every pull request.

## 5. Open a draft PR

Open the PR as a **draft** and fill in the
[template](../.github/pull_request_template.md). In a draft, `PR rules` checks
only the branch, the title and the links.

The title is `<type>(<scope>): <summary>`, in English and in the imperative. The
scope is the ID, or the package if there is none:

- `feat(F0011): add song sheets`
- `fix(B0002): ignore ghost repeats in legato takes`
- `docs: explain how to record a take`

The types are `feat`, `fix`, `docs`, `refactor`, `perf`, `test`, `ci` and
`chore`. Add `!` before the colon if the change breaks the CLI or the JSON
report.

Do not link to Claude, its sessions or its artifacts in the description, comments,
reviews or commit messages. PRs are public and those pages are private. To
mention a design, name its components. The only exception is the line
`Generated by Claude Code`, which its GitHub connection adds to everything it sends:
it leads to the product, not to a session. Never write it yourself.

One PR covers one issue. Write `Closes #12` so that GitHub closes the issue on
merge, or `Part of #12` if more PRs follow.

## 6. Review

1. Run `/code-review high <PR number>` in Claude Code. `xhigh` and `max` also
   count.
2. [Post the review](#post-the-review) on the PR, before fixing anything.
3. Fix each valid finding. If you reject one, explain why in its thread.
4. Run the checks from step 4 again if the code changed.
5. Reply to each thread with its outcome and resolve it.
6. Record the level and the outcome in the description, for example:

   ```markdown
   - **Code review:** high, 3 findings: 2 fixed, 1 rejected
   ```

   Do it after posting the review: editing the description runs `PR rules` again, and
   posting a review does not.

If later commits change behavior, review them, post that review too and update the
line. CI checks that a review was posted and that the line is there, not how good the
review was.

### Post the review

Send one GitHub review of type "Comment", with a summary and one inline comment per
finding. Post it even if there are no findings.

**Summary**

```markdown
## Code review · high

**Commit:** 25bc66d · **Findings:** 2 (1 blocking)

| # | severity | file | finding |
|---|---|---|---|
| 1 | blocking | `src/tonematch/songs/io.py` | A repeated key silently loses its first value |
| 2 | non-blocking | `src/tonematch/songs/lint.py` | A repeated parameter gives no warning |
```

Without findings, replace the table with "No important findings." and one line on
what was reviewed.

**Inline comment**, on the line of the finding. The first line follows
[Conventional Comments](https://conventionalcomments.org/):

```markdown
**issue (blocking):** A repeated key silently loses its first value.

**When it happens:** a block has `{"Gain": 40, "Gain": 60}`. The sheet is reported as valid.
**Suggested fix:** reject repeated keys when reading the JSON.
```

| part | values |
|---|---|
| label | `issue` (a defect), `suggestion` (an improvement), `question` |
| severity | `blocking` (must be resolved before the merge), `non-blocking` |

**Outcome**, as a reply in the thread:

```markdown
**Fixed** in da0edd5.
**Rejected:** the catalog already checks this when it loads.
**Deferred** to #31.
```

If a finding is not on a line that the PR changes, GitHub does not accept an inline
comment there. Leave it in the summary, with its outcome under the table.

## 7. Close

1. When every task is done, archive the change in the same PR, so `specs/`
   always describes what is in `main`:

   ```bash
   npx @fission-ai/openspec@2.4.2 archive <name> --yes
   ```

   `--yes` also archives a change with open tasks, so check `tasks.md` first.

2. Update the links in the feature record, then complete its "Outcome" and
   "History" sections and its status in the index.
3. Mark the PR as ready for review. `PR rules` now checks the description too.
4. Merge it once every check is green and every review thread is resolved. The
   repository owner allows an assistant to do it for its own PRs. Prefer "Squash and
   merge": the PR title becomes the commit message.

If a feature takes several PRs, archive the change in the last one.

## Releases

The repository owner decides when to release. In one PR titled
`chore: release X.Y.Z`, update the version in `pyproject.toml` and
`src/tonematch/__init__.py`, and move "Unreleased" in the changelog under the new
version. After the merge, tag the commit `vX.Y.Z`.

## What `PR rules` checks

[`scripts/check_pr.py`](../scripts/check_pr.py) reads the changed files and the
PR description.

| if the PR changes | it needs |
|---|---|
| anything | a branch and a title in the format above, and no links to Claude in the description |
| `src/` | an `Issue:` line with its number |
| `src/` | a file in `openspec/changes/` or `docs/fixes/`, or a `No spec:` line with the reason. That line also replaces the issue |
| `src/tonematch/web/static/` | a `Design system:` line with the components or tokens used |
| `src/`, `scripts/` or `.github/workflows/` | a `Code review:` line that starts with `high`, `xhigh` or `max` and gives the outcome, and a posted review that starts with `## Code review · high` (or `xhigh`, `max`) |

To try it locally:

```bash
PR_TITLE="feat(F0011): add song sheets" PR_BRANCH="$(git branch --show-current)" \
  PR_BODY="$(cat body.md)" python scripts/check_pr.py --base origin/main
```
