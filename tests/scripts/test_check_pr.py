"""Tests for the pull request rules in scripts/check_pr.py."""

import os
import subprocess
from pathlib import Path

import pytest

from scripts import check_pr

TEMPLATE = Path(__file__).parents[2] / ".github" / "pull_request_template.md"
CODE = "src/tonematch/report.py"
VIEW = "src/tonematch/web/static/app.js"
CHANGE = "openspec/changes/add-x/tasks.md"
ISSUE = "- **Issue:** Closes #12\n"
REVIEW = "- **Code review:** high, no findings\n"


def pull_request(*files, body="", title="feat(F0011): add song sheets", branch="feat/F0011-songs"):
    return check_pr.PullRequest(title=title, branch=branch, body=body, files=files)


def content(*files, body=""):
    return check_pr.content_problems(pull_request(*files, body=body))


@pytest.mark.parametrize(
    "branch",
    [
        "feat/F0011-song-sheets",
        "fix/B0002-delay-false-positive",
        "fix/typo",
        "docs/R0001-sysex",
        "docs/ADR-0005-storage",
        "chore/feature-workflow",
        "claude/project-thread-0sbp61",
        "revert-12-feat/F0011-song-sheets",
    ],
)
def test_valid_branches(branch):
    assert check_pr.naming_problems(pull_request(branch=branch)) == []


@pytest.mark.parametrize(
    "branch", ["", "song-sheets", "feat/song-sheets", "feature/F0011-x", "fix/Bad_Name", "main"]
)
def test_invalid_branches(branch):
    (problem,) = check_pr.naming_problems(pull_request(branch=branch))
    assert problem.startswith("Branch")


@pytest.mark.parametrize(
    "title",
    [
        "feat(F0011): add song sheets",
        "fix: handle empty takes",
        "feat(report)!: drop field",
        'Revert "feat(F0011): add song sheets"',
    ],
)
def test_valid_titles(title):
    assert check_pr.naming_problems(pull_request(title=title)) == []


@pytest.mark.parametrize("title", ["", "Add song sheets", "F0011: add", "feat:", "feature: add"])
def test_invalid_titles(title):
    (problem,) = check_pr.naming_problems(pull_request(title=title))
    assert problem.startswith("Title")


def test_docs_only_needs_no_content():
    assert content("docs/architecture.md") == []


@pytest.mark.parametrize(
    "spec",
    [CHANGE, "openspec/changes/archive/2027-01-01-add-x/tasks.md", "docs/fixes/B0002-y.md"],
)
def test_code_with_spec_issue_and_review_passes(spec):
    assert content(CODE, spec, body=ISSUE + REVIEW) == []


def test_code_without_spec_fails():
    (problem,) = content(CODE, body=ISSUE + REVIEW)
    assert "without a spec" in problem


@pytest.mark.parametrize("issue", ["", "- **Issue:** later\n"])
def test_code_without_issue_fails(issue):
    (problem,) = content(CODE, CHANGE, body=issue + REVIEW)
    assert "without an issue" in problem


def test_reason_replaces_the_spec_and_the_issue():
    assert content(CODE, body=f"- **No spec:** typo in a message\n{REVIEW}") == []


@pytest.mark.parametrize("value", ["N/A (see Spec above)", "no, see Spec", "None - has one"])
def test_no_spec_that_does_not_apply_is_not_a_reason(value):
    assert len(content(CODE, body=f"- **No spec:** {value}\n{REVIEW}")) == 2


def test_pr_with_a_spec_needs_the_issue_even_with_a_reason():
    (problem,) = content(CODE, CHANGE, body=f"- **No spec:** small change\n{REVIEW}")
    assert "without an issue" in problem


def test_views_need_the_design_system():
    (problem,) = content(VIEW, CHANGE, body=ISSUE + REVIEW)
    assert "Design system" in problem
    body = f"- **Design system:** Card, Button\n{ISSUE}{REVIEW}"
    assert content(VIEW, CHANGE, body=body) == []


@pytest.mark.parametrize("path", ["scripts/check_pr.py", ".github/workflows/ci.yml"])
def test_tooling_needs_only_the_review(path):
    (problem,) = content(path)
    assert "without a review" in problem
    assert content(path, body=REVIEW) == []


def test_untouched_template_does_not_count_as_filled_in():
    assert len(content(VIEW, body=TEMPLATE.read_text(encoding="utf-8"))) == 4


def test_template_has_every_label_the_check_reads():
    filled = TEMPLATE.read_text(encoding="utf-8").replace("<!--", "").replace("-->", "")
    for label in ("Issue", "No spec", "Design system", "Code review"):
        assert pull_request(body=filled).field(label)


@pytest.mark.parametrize("value", ["", " N/A", " pending.", " <!-- none -->"])
def test_placeholder_values_are_empty(value):
    assert pull_request(body=f"- **Issue:**{value}\nnext line").field("Issue") == ""


def test_field_accepts_windows_line_endings():
    assert pull_request(body="a\r\n- **No spec:** typo\r\nb").field("No spec") == "typo"


@pytest.mark.parametrize(
    ("value", "accepted"),
    [
        ("high, 2 findings: 2 fixed", True),
        ("xhigh: no findings", True),
        ("Max — no findings", True),
        ("high,no findings", True),
        ("high, pending", False),
        ("high: TODO.", False),
        ("high", False),
        ("high —", False),
        ("medium, no findings", False),
        ("highly recommended", False),
    ],
)
def test_review_needs_level_and_outcome(value, accepted):
    assert check_pr.has_review(value) is accepted


def test_review_level_can_be_formatted_as_code():
    body = "- **Code review:** `high`, no findings"
    assert check_pr.has_review(pull_request(body=body).field("Code review"))


@pytest.fixture
def repo_with_code(tmp_path, monkeypatch):
    """A repository whose current branch adds one file in src/."""

    def git(*args):
        identity = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
        subprocess.run(["git", *identity, "-c", "commit.gpgsign=false", *args], check=True)

    # A git hook exports variables that would point these commands at the real repository.
    for name in [name for name in os.environ if name.startswith("GIT_")]:
        monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)
    git("init", "-q", "-b", "main")
    git("commit", "-q", "--allow-empty", "-m", "base")
    git("checkout", "-q", "-b", "feature")
    source = tmp_path / "src" / "añadir.py"
    source.parent.mkdir()
    source.write_text("x = 1\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "code")
    monkeypatch.setenv("PR_TITLE", "fix: add a file")
    monkeypatch.setenv("PR_BRANCH", "fix/add-file")
    monkeypatch.setenv("PR_BODY", "")
    monkeypatch.delenv("PR_DRAFT", raising=False)


@pytest.mark.usefixtures("repo_with_code")
def test_main_reads_the_diff_and_the_description(monkeypatch, capsys):
    assert check_pr.main(["--base", "main"]) == 1
    assert "without a spec" in capsys.readouterr().err

    monkeypatch.setenv("PR_BODY", f"No spec: test\n{REVIEW}")
    assert check_pr.main(["--base", "main"]) == 0


@pytest.mark.usefixtures("repo_with_code")
def test_main_checks_only_names_in_drafts(monkeypatch, capsys):
    monkeypatch.setenv("PR_DRAFT", "true")
    assert check_pr.main(["--base", "main"]) == 0

    monkeypatch.setenv("PR_TITLE", "Add a file")
    assert check_pr.main(["--base", "main"]) == 1
    assert "Title" in capsys.readouterr().err


@pytest.mark.parametrize(
    "body",
    [
        "Generated with [Claude Code](https://claude.com/claude-code)",
        "https://claude.ai/code/session_x",
        "<!-- see claude.ai/artifact/x -->",
        "[design](https://CLAUDE.AI/artifact/x)",
    ],
)
def test_links_to_claude_are_rejected(body):
    (problem,) = check_pr.link_problems(pull_request(body=body))
    assert "links to Claude" in problem


def test_naming_the_tool_is_allowed():
    body = "Read `CLAUDE.md` and run /code-review in Claude Code. See https://example.com/claude"
    assert check_pr.link_problems(pull_request(body=body)) == []


def test_automatic_footer_is_allowed_but_not_a_session():
    footer = "\n\n---\n_Generated by [Claude Code](https://claude.ai/code)_"
    assert check_pr.link_problems(pull_request(body="Text" + footer)) == []
    session = "https://claude.ai/code/session_x"
    assert len(check_pr.link_problems(pull_request(body=session + footer))) == 1


def reviewed(reviews):
    pr = check_pr.PullRequest("t", "b", ISSUE + REVIEW, (CODE, CHANGE), reviews)
    return check_pr.content_problems(pr)


@pytest.mark.parametrize(
    "reviews",
    [
        None,  # run by hand, without access to GitHub
        "## Code review · high\n\n**Commit:** 25bc66d",
        "Looks good\n## Code review · xhigh\r\n\r\nNo important findings.",
    ],
)
def test_posted_review_passes(reviews):
    assert reviewed(reviews) == []


@pytest.mark.parametrize("reviews", ["", "LGTM", "## Code review · low", "## Code review: high"])
def test_code_without_a_posted_review_fails(reviews):
    (problem,) = reviewed(reviews)
    assert "not posted" in problem


def test_documents_need_no_posted_review():
    pr = check_pr.PullRequest("t", "b", "", ("docs/workflow.md",), "")
    assert check_pr.content_problems(pr) == []
