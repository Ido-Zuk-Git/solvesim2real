#!/usr/bin/env python3
"""Check that a pull request that fixes something has a test that shows it: one that fails on the code before the change.

    python3 tools/check_tests.py --base origin/main [--fixes] [--override]

The test files the pull request adds or changes are run against the base's code, with the pull request's tests/ folder.
 - One of them fails there: good, the tests notice when the change is undone.  (That they pass with the change is
   checked by the unit tests.)
 - All pass there, or no test file changed: with --fixes (or when $PR_BODY names an issue it closes, "Fixes #12") this is
   an error; for any other change, such as a refactoring, a warning.
Only code in tools/, agents/, site/ and frameworks/ counts; examples/ and a pull request that changes no code are skipped.
--override reports the problems without failing (CI: the label "maintainer-override").
It runs the tests of the pull request: use it where that is safe, as in the CI job, which holds no secrets.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CODE = re.compile(r"(tools|agents|site|frameworks)/(?!(.*/)?examples/).*\.(py|sh)")
TEST = re.compile(r"tests/(.*/)?test_[^/]*\.py")
CLOSES = re.compile(r"\b(close[sd]?|fix(e[sd])?|resolve[sd]?):?\s+(#\d+|https://github\.com/\S+/issues/\d+)", re.I)
TIMEOUT_S = 600


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=root, check=True, text=True, capture_output=True).stdout


def changed(root: Path, base: str) -> tuple[list[str], list[str]]:
    """-> (code files changed since the base, test files added or changed)."""

    def names(*flt: str) -> list[str]:
        return git(root, "diff", "--name-only", "--no-renames", *flt, f"{base}...HEAD").splitlines()

    return ([f for f in names() if CODE.fullmatch(f)], [f for f in names("--diff-filter=AM") if TEST.fullmatch(f)])


def fails_on_base(root: Path, base: str, tests: list[str]) -> tuple[bool, str]:
    """Run the test files against the code of the commit the pull request starts from -> (one failed, the output)."""
    start = git(root, "merge-base", base, "HEAD").strip()
    tmp = Path(tempfile.mkdtemp(prefix="ss2r-base-"))
    tree = tmp / "tree"
    try:
        git(root, "worktree", "add", "--quiet", "--detach", str(tree), start)
        git(tree, "checkout", "--quiet", git(root, "rev-parse", "HEAD").strip(), "--", "tests")
        r = subprocess.run(
            [sys.executable, "-m", "unittest", *tests],
            cwd=tree,
            env={**os.environ, "PYTHONPATH": str(tree / "tests")},  # as with `discover -s tests`: they may import each other
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            timeout=TIMEOUT_S,
            check=False,
        )
        return r.returncode != 0, r.stdout
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(tree)], cwd=root, capture_output=True, check=False)
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True, help="the branch the pull request goes to, e.g. origin/main")
    ap.add_argument("--fixes", action="store_true", help="the change fixes a problem: a test that shows it is required")
    ap.add_argument("--override", action="store_true", help="report, but do not fail")
    a = ap.parse_args(argv)
    code, tests = changed(root, a.base)
    if not code:
        print("no code changed: nothing to check")
        return 0
    if tests:
        failed, out = fails_on_base(root, a.base, tests)
        if failed:
            print(f"ok: the changed tests fail on the code before this change ({', '.join(tests)})")
            return 0
        problem = (
            f"the changed tests also pass on the code before this change, so they do not show what it fixes: {', '.join(tests)}"
        )
        print(out[-2000:])
    else:
        problem = f"code changed, but no test: {', '.join(code)}"
    required = (a.fixes or bool(CLOSES.search(os.environ.get("PR_BODY") or ""))) and not a.override
    print(f"::{'error' if required else 'warning'} title=Tests of this change::{problem}")
    return int(required)


if __name__ == "__main__":
    sys.exit(main())
