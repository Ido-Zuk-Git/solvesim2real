#!/usr/bin/env python3
"""Check that a submitted correction is the one sent upstream: for every finding with an upstream PR that a pull request
adds or changes, read that PR on GitHub and compare it with the correction in the results folder.

    python3 tools/check_upstream.py --base origin/main [--override]

A finding passes when the upstream PR exists, was opened by the finding's contributor, not before the human verified the
correction, and changes the same lines as the submitted diff (correction.diff): the same files, and in each the same
added and removed lines, whatever their order, their spacing and the lines around them.  A difference in a test file only
(a folder test or tests, or a file test_* or *_test.*) is a warning.  It compares the two at the time of the check: an
upstream PR may well change later, in review.  Whether the correction is right is not checked.

Needs the network, git and the base branch fetched; reads public pull requests only, with $GITHUB_TOKEN when set (a higher
rate limit).  A PR that cannot be read fails the check.  --override (the "maintainer-override" label, as in
tools/check_ownership.py) turns the problems into warnings.  Exit 1 when a problem remains.
"""

from __future__ import annotations

import argparse
import collections
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_ownership as O
import ss2r_registry as R
import track_prs

MAX_DIFF = 20_000_000
HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+\d+(?:,(\d+))? @@")
TEST_FILE = re.compile(r"(^|/)(tests?/|test_[^/]*$|[^/]*_test\.[^/]*$)")


def _name(text: str) -> str:
    """The path of a '--- a/x' or '+++ b/x' line, without its prefix and any date after a tab."""
    return re.sub(r"^[ab]/", "", text.split("\t", maxsplit=1)[0].strip().strip('"'))


def changed_lines(diff: str) -> dict[str, collections.Counter[str]]:
    """A unified diff -> {file: its added and removed lines, counted}; blank lines and spacing do not count.  Lines are
    told from headers by the lengths each hunk states, so a changed line that looks like a header is read as a line; one
    beyond the stated length is counted too (a tool applying the diff might not ignore it)."""
    files: dict[str, collections.Counter[str]] = {}
    cur, old, minus, plus = None, "", 0, 0
    for line in diff.split("\n"):  # not splitlines(): a form feed inside a line does not end it
        if minus > 0 or plus > 0:
            sign = line[:1]
            minus -= sign in ("-", " ", "")
            plus -= sign in ("+", " ", "")
            if cur is not None and sign and sign in "+-" and line[1:].strip():
                files[cur][sign + " ".join(line[1:].split())] += 1
        elif line.startswith("diff --git "):
            m = re.match(r'diff --git "?(?:a/)?(.+?)"? "?(?:b/)?(.+?)"?$', line)
            half = line[len("diff --git ") :]
            same = re.fullmatch(r"a/(.+) b/\1", half)  # a path may hold spaces
            cur = same.group(1) if same else m.group(2) if m else half
            files.setdefault(cur, collections.Counter())
        elif line.startswith("--- "):
            old = _name(line[4:])
        elif line.startswith("+++ "):
            new = _name(line[4:])
            cur = old if new == "/dev/null" else new
            files.setdefault(cur, collections.Counter())
        elif cur is not None and (m := HUNK.match(line)):
            minus, plus = (int(x) if x is not None else 1 for x in m.groups())
        elif cur is not None and line.startswith(("Binary files ", "GIT binary patch")):
            files[cur]["(binary)"] = 1
        elif cur is not None and line[:1] in ("+", "-") and line.strip() != "--":  # "-- " ends a mailed patch
            files[cur][line[0] + " ".join(line[1:].split())] += 1
    return files


def compare(submitted: str, upstream: str) -> tuple[list[str], list[str]]:
    """-> (differences outside test files, differences in test files), one text per file."""
    a, b = changed_lines(submitted), changed_lines(upstream)
    out: list[str] = []
    tests: list[str] = []
    for f in sorted(set(a) | set(b)):
        if f not in b:
            why = "is changed only in the submitted correction"
        elif f not in a:
            why = "is changed only in the upstream PR"
        elif a[f] != b[f]:
            why = (
                f"differs: {sum((a[f] - b[f]).values())} changed line(s) only in the submitted correction, "
                f"{sum((b[f] - a[f]).values())} only in the upstream PR"
            )
        else:
            continue
        (tests if TEST_FILE.search(f) else out).append(f"{f} {why}")
    if not any(not TEST_FILE.search(f) for f in a):
        out.append("the submitted correction changes nothing outside test files")
    return out, tests


def read_upstream(
    url: str, token: str | None = None, opener: Callable[..., Any] = urllib.request.urlopen, wait: float = 2.0
) -> tuple[dict[str, Any], str]:
    """-> (state, dates and author as tools/track_prs.py reads them, the PR's diff).  A failure other than "not found" is
    tried three times."""
    m = track_prs.URL_RE.match(url)
    if not m:
        raise ValueError(f"not a GitHub pull request URL: {url}")
    owner, repo, n = m.groups()

    def diff() -> str:
        req = urllib.request.Request(  # noqa: S310  # track_prs.API: GitHub's own address
            f"{track_prs.API}/repos/{owner}/{repo}/pulls/{n}",
            headers={
                "Accept": "application/vnd.github.diff",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "solvesim2real-check",
            },
        )
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with opener(req, timeout=30) as r:
            data: bytes = r.read(MAX_DIFF + 1)
        if len(data) > MAX_DIFF:
            raise ValueError("its diff is too large to compare")
        return data.decode("utf-8", errors="replace")

    for left in (2, 1, 0):
        try:
            return track_prs.fetch_pr(url, token, opener), diff()
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if not left or getattr(e, "code", 0) in (404, 406, 410):
                raise
            time.sleep(wait)
    raise AssertionError("not reached: the last try returns or raises")


def to_check(
    base: dict[str, str | None], head: dict[str, str | None], changed: list[str]
) -> list[tuple[str, dict[str, Any], dict[str, Any]]]:
    """The findings with an upstream PR whose PR, correction, contributor or verification this change adds or alters.
    -> [(where, run, finding)]"""
    old: dict[O.RunKey, dict[str, Any]] = {}
    for t in base.values():
        old.update(O.runs_of(t))
    out = []
    for t in head.values():
        for key, run in O.runs_of(t).items():
            before = {f.get("id"): f for f in (old.get(key) or {}).get("findings") or [] if isinstance(f, dict)}

            def facts(f: dict[str, Any] | None) -> tuple[Any, ...]:
                f = f or {}
                return (
                    (f.get("upstream_pr") or {}).get("url"),
                    (f.get("correction") or {}).get("diff"),
                    f.get("contributor"),
                    (f.get("human_verification") or {}).get("correction_date"),
                )

            for f in run.get("findings") or []:
                if (
                    isinstance(f, dict)
                    and (f.get("upstream_pr") or {}).get("url")
                    and (facts(f) != facts(before.get(f.get("id"))) or (f.get("correction") or {}).get("diff") in changed)
                ):
                    out.append((f"run {key[2]} of {key[0]}/{key[1]}, finding {f.get('id')}", run, f))
    return out


def check(
    where: str, run: dict[str, Any], f: dict[str, Any], root: Path, read: Callable[[str], tuple[dict[str, Any], str]]
) -> tuple[list[str], list[str]]:
    """One finding. -> (problems, warnings)"""
    url, link = f["upstream_pr"]["url"], (f.get("correction") or {}).get("diff")
    if not track_prs.URL_RE.match(str(url)):
        return [f"{where}: {url!r} is not a GitHub pull request URL"], []
    folder = (root / "contributions").resolve()
    path = root / str(link or "")
    if not link or not path.is_file() or path.is_symlink() or not path.resolve().is_relative_to(folder):
        return [f"{where}: an upstream PR needs the correction it sent as a file in the results folder (correction.diff)"], []
    try:
        pr, upstream = read(url)
    except urllib.error.HTTPError as e:
        return [
            f"{where}: {url} "
            + (
                "does not exist or is not public"
                if e.code in (404, 410)
                else f"could not be read (HTTP {e.code}): run the check again"
            )
        ], []
    except (urllib.error.URLError, ValueError, TimeoutError, OSError) as e:
        return [f"{where}: {url} could not be read ({e}): run the check again"], []
    out, who = [], f.get("contributor") or run.get("contributor")
    if not O.same_user(pr["author"], who):
        out.append(f"{where}: {url} was opened by @{pr['author']}, not by the contributor @{who}")
    verified = (f.get("human_verification") or {}).get("correction_date")
    if verified and pr["created_at"] and R._before(pr["created_at"], verified):  # noqa: SLF001  # validate.py's own comparison
        out.append(f"{where}: {url} was opened ({pr['created_at']}) before the human verified the correction ({verified})")
    differ, tests = compare(path.read_text(encoding="utf-8", errors="replace"), upstream)
    out += [f"{where}: {link} is not what {url} changes: {x}" for x in differ]
    return out, [f"{where}: {link} and {url}: {x}" for x in tests]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--base", required=True, help="the base branch's commit or ref")
    ap.add_argument("--override", action="store_true", help="a maintainer allowed it: report, do not fail")
    ap.add_argument("--root", type=Path, default=O.ROOT)
    a = ap.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN") or None
    todo = to_check(*O.read_change(a.root, a.base))
    found = []
    for where, run, f in todo:
        errors, warnings = check(where, run, f, a.root, lambda url: read_upstream(url, token))
        found += errors
        for w in warnings:
            print(f"warning: {w}")
    for x in found:
        print(f"{'warning' if a.override else 'error'}: {x}")
    print(
        f"upstream: {len(todo)} correction(s) compared, {len(found)} problem(s){' (overridden)' if found and a.override else ''}"
    )
    return 1 if found and not a.override else 0


if __name__ == "__main__":
    sys.exit(main())
