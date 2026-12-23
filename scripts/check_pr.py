"""Check that a pull request follows docs/workflow.md.

Reads the files changed since a base commit, the PR title, branch and description
from environment variables, and optionally a file with the reviews posted on the PR.
Exits with 1 and lists what is missing.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

SOURCE = "src/"
VIEWS = "src/tonematch/web/static/"
SPECS = ("openspec/changes/", "docs/fixes/")
REVIEWED = (SOURCE, "scripts/", ".github/workflows/")
# Values that mean "not filled in" or "does not apply", with or without a remark
# after them: "N/A (see Spec)" is empty, but "No visual change" is a reason.
EMPTY = re.compile(
    r"\W*|(?:n/?a|none|no|tbd|to-?do|pending|wip)(?:\s*[,.;:(—].*|\s+-.*)?", re.IGNORECASE
)
REVIEW = re.compile(r"(?:high|xhigh|max)(?![\w-])\W*(\w.*)", re.IGNORECASE)

# A posted review starts with this heading (docs/workflow.md, "Post the review").
POSTED = re.compile(r"^## Code review · (?:high|xhigh|max)[ \t]*\r?$", re.MULTILINE)
# PRs are public and must make sense without access to a private Claude page or session.
PRIVATE_LINK = re.compile(r"\b(?:claude\.(?:ai|com|site)|claude\.new)\b", re.IGNORECASE)

TYPES = ("feat", "fix", "docs", "refactor", "perf", "test", "ci", "chore")
_TYPE = "|".join(TYPES)
# GitHub writes the titles and branches of reverts. Claude Code sessions that can
# only push to their own branch use claude/.
TITLE = re.compile(rf'(?:{_TYPE})(?:\([\w./-]+\))?!?: \S.*|Revert ".+')
BRANCH = re.compile(
    rf"feat/F\d{{4}}-[a-z0-9-]+|(?!feat/)(?:{_TYPE})/(?:[A-Z]+-?\d{{4}}-)?[a-z0-9-]+"
    r"|claude/.+|revert-\d+-.+"
)


@dataclass(frozen=True)
class PullRequest:
    """The parts of a pull request that the rules look at."""

    title: str
    branch: str
    body: str
    files: tuple[str, ...]
    reviews: str | None = None  # text of the reviews posted on GitHub; None: not known

    def touches(self, *prefixes: str) -> bool:
        """Tell whether any changed file is under one of the prefixes."""
        return any(name.startswith(prefixes) for name in self.files)

    def field(self, label: str) -> str:
        """Return the text after `label:` in the description, or "" if it is not filled in."""
        text = re.sub(r"<!--.*?-->", "", self.body, flags=re.DOTALL)
        text = re.sub(r"[*`]", "", text)
        pattern = rf"^[ \t]*(?:-[ \t]+)?{re.escape(label)}[ \t]*:(.*)$"
        match = re.search(pattern, text, re.MULTILINE | re.IGNORECASE)
        value = match.group(1).strip() if match else ""
        return "" if EMPTY.fullmatch(value) else value


def has_review(value: str) -> bool:
    """Tell whether a `Code review` value gives an accepted level followed by an outcome."""
    match = REVIEW.fullmatch(value)
    return bool(match) and not EMPTY.fullmatch(match.group(1))


def naming_problems(pr: PullRequest) -> list[str]:
    """List the naming rules that the PR breaks. They apply to drafts too."""
    found = []
    if not BRANCH.fullmatch(pr.branch):
        found.append(
            f'Branch "{pr.branch}" does not follow <type>/<ID>-<short-name>, '
            "for example feat/F0011-song-sheets."
        )
    if not TITLE.fullmatch(pr.title):
        found.append(
            f'Title "{pr.title}" does not follow <type>(<scope>): <summary>, '
            f'for example "feat(F0011): add song sheets". Types: {", ".join(TYPES)}.'
        )
    return found


def link_problems(pr: PullRequest) -> list[str]:
    """List the links that a PR cannot have. They apply to drafts too."""
    if PRIVATE_LINK.search(pr.body):
        return [
            (
                "The description links to Claude. Remove links to Claude, its sessions and its "
                "artifacts, including the ones a tool adds at the end."
            )
        ]
    return []


def content_problems(pr: PullRequest) -> list[str]:
    """List the traceability and review rules that the PR breaks."""
    found = []
    has_spec = pr.touches(*SPECS)
    # A change small enough to have no spec does not need an issue either.
    if pr.touches(SOURCE) and (has_spec or not pr.field("No spec")):
        if not has_spec:
            found.append(
                "src/ changes without a spec. Update a change in openspec/changes/ or a document "
                'in docs/fixes/, or add "No spec: <reason>" to the PR description.'
            )
        if not re.search(r"#\d+|/issues/\d+", pr.field("Issue")):
            found.append('src/ changes without an issue. Add "Issue: Closes #<number>".')
    if pr.touches(VIEWS) and not pr.field("Design system"):
        found.append('web/static/ changes. Add "Design system: <components and tokens used>".')
    if pr.touches(*REVIEWED) and not has_review(pr.field("Code review")):
        found.append(
            "Code changes without a review. Run /code-review high and add "
            '"Code review: high, <outcome>".'
        )
    if pr.touches(*REVIEWED) and pr.reviews is not None and not POSTED.search(pr.reviews):
        found.append(
            'The code review is not posted on the PR. Post it as a review that starts with "## Code '
            'review · high" (docs/workflow.md, step 6). Then edit the description to run this '
            "check again."
        )
    return found


def changed_files(base: str) -> tuple[str, ...]:
    """Return the paths changed between the merge base with `base` and HEAD."""
    # --no-renames lists both sides of a move, so moving code out of src/ still counts.
    command = ["git", "diff", "--name-only", "--no-renames", "-z", f"{base}...HEAD"]
    output = subprocess.run(command, check=True, capture_output=True, text=True).stdout
    return tuple(name for name in output.split("\0") if name)


def main(argv: list[str] | None = None) -> int:
    """Run the check from the command line."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", required=True, help="commit or branch the PR merges into")
    parser.add_argument("--reviews", type=Path, help="file with the text of the posted reviews")
    args = parser.parse_args(argv)

    env = os.environ
    pr = PullRequest(
        title=env.get("PR_TITLE", ""),
        branch=env.get("PR_BRANCH", ""),
        body=env.get("PR_BODY", ""),
        files=changed_files(args.base),
        reviews=args.reviews.read_text(encoding="utf-8") if args.reviews else None,
    )
    found = naming_problems(pr) + link_problems(pr)
    if env.get("PR_DRAFT") != "true":
        found += content_problems(pr)
    for problem in found:
        print(f"- {problem}", file=sys.stderr)
    if found:
        print("See docs/workflow.md.", file=sys.stderr)
        return 1
    print("The PR follows the workflow.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
