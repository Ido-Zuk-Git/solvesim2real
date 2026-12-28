#!/usr/bin/env python3
"""Guard other contributors' results and credit: a pull request may not remove a run, change a run's record or change
files in a run's results folder when that run (in the base branch) belongs to someone else, nor credit someone else.  A
pull request with results holds one run (its results folder and its case's progress record) and nothing else.

    python3 tools/check_ownership.py --base origin/main --author <GitHub user of the PR> [--override]

A run belongs to its `contributor` (registry/progress/<benchmark>/<case slug>.json; GitHub user names ignore letter
case).  A file moved out of a results folder counts as removed from it.  Allowed without --override: your own runs; new
runs under your own name; the PR tracker's own updates (author github-actions[bot]) of `upstream_pr` fields only.  Of an
upstream PR a contributor gives only the URL: its state, dates and author, which decide the leaderboard, come from the
tracker.  The fields above the runs of a record that holds someone else's run stay as they are (an empty scene may be
named).  --override (a maintainer's "maintainer-override" label on
the PR, see .github/workflows/validate.yml) turns the problems into warnings.  Exit 1 when a problem remains.
Needs git and the base branch fetched (actions/checkout with fetch-depth: 0).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

RunKey = tuple[Any, str, Any]  # (benchmark, case slug, run id), as an unchecked record gives them
ROOT = Path(__file__).resolve().parent.parent
BOT = "github-actions[bot]"
TRACKED = {"state", "created_at", "merged_at", "closed_at", "author", "last_checked"}


def git(*args: str, cwd: Path = ROOT) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def git_paths(*args: str, cwd: Path = ROOT) -> list[str]:
    """The paths a git command lists with -z: as they are, never quoted or split at a space."""
    return [p for p in git(*args, cwd=cwd).split("\0") if p]


def same_user(a: object, b: object) -> bool:
    """GitHub user names are compared without letter case."""
    return bool(a) and bool(b) and str(a).lower() == str(b).lower()


def slug(case_id: object) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(case_id)).strip("_") or "_"


def runs_of(text: str | None) -> dict[RunKey, dict[str, Any]]:
    """A record file's text -> {(benchmark, case slug, run id): run}."""
    if not text:
        return {}
    try:
        doc = json.loads(text)
    except ValueError:
        return {}
    rec = doc if isinstance(doc, dict) else {}
    return {(rec.get("benchmark"), slug(rec.get("case")), r.get("id")): r for r in rec.get("runs") or [] if isinstance(r, dict)}


def top_fields(text: str) -> dict[str, Any]:
    """A record's fields other than its runs."""
    try:
        doc = json.loads(text)
    except ValueError:
        return {}
    return {k: v for k, v in doc.items() if k != "runs"} if isinstance(doc, dict) else {}


def only_tracker_fields(old: dict[str, Any], new: dict[str, Any]) -> bool:
    """The two runs differ only in upstream_pr fields the PR tracker writes."""

    def strip(run: dict[str, Any]) -> dict[str, Any]:
        copy: dict[str, Any] = json.loads(json.dumps(run))
        for f in copy.get("findings") or []:
            pr = f.get("upstream_pr") or {}
            for k in TRACKED:
                pr.pop(k, None)
        return copy

    return strip(old) == strip(new)


def credit_problems(where: str, run: dict[str, Any], author: str, known: dict[str | None, dict[str, Any]]) -> list[str]:
    """A run that this PR adds or changes: credited to the PR's author only, with no tracker field of their own making.
    known: {PR URL: the upstream_pr fields already in the base branch}."""
    out = []
    who = [("contributor", run.get("contributor"))]
    for f in run.get("findings") or []:
        if not isinstance(f, dict):
            continue
        if f.get("contributor"):
            who.append((f"finding {f.get('id')}: contributor", f["contributor"]))
        pr = f.get("upstream_pr") or {}
        have = known.get(pr.get("url"), {})
        own = sorted(k for k in TRACKED if pr.get(k) is not None and pr[k] != have.get(k))
        if own:
            out.append(
                f"{where}: finding {f.get('id')}: upstream_pr {', '.join(own)}: leave null; the daily tracker reads "
                "it from GitHub"
            )
    out += [
        f"{where}: {k} must be the author of this pull request (@{author}), not {'@' + v if v else 'empty'}"
        for k, v in who
        if not same_user(v, author)
    ]
    return out


def scope_problems(base: dict[str, str | None], head: dict[str, str | None], changed: list[str], author: str) -> list[str]:
    """Results come in a pull request of their own: one run's folder, its case's record, and no other file.  A pull request
    that touches no results is not concerned, nor is the tracker's, which updates many records."""
    parts = [p.split("/") for p in changed if p.startswith("contributions/") and p.count("/") >= 4]
    folders: set[RunKey] = {(x[1], x[2], x[3]) for x in parts}
    records = [p for p in changed if p.startswith("registry/progress/")]
    if (not folders and not records) or (author == BOT and len(records) == len(changed)):
        return []
    old: dict[RunKey, dict[str, Any]] = {}
    new: dict[RunKey, dict[str, Any]] = {}
    for texts, into in ((base, old), (head, new)):
        for t in texts.values():
            into.update(runs_of(t))
    runs = folders | {k for k in set(old) | set(new) if old.get(k) != new.get(k)}
    out = []
    if len(runs) > 1:
        out.append(
            f"holds {len(runs)} runs ({', '.join('/'.join(map(str, k)) for k in sorted(runs, key=str)[:4])}"
            f"{', ...' if len(runs) > 4 else ''}): send one pull request per run"
        )
    elif not runs and len(records) > 1:
        out.append(f"changes {len(records)} progress records: send one pull request per case")
    mine = tuple(f"contributions/{b}/{s}/{r}/" for b, s, r in runs)
    own = {f"registry/progress/{b}/{s}.json" for b, s, _ in runs} or set(records)
    other = [p for p in changed if p not in own and not p.startswith(mine)]
    if other:
        out.append(
            "holds results and other changes; results come in a pull request of their own. Move to another one: "
            + ", ".join(other[:5])
            + (f" and {len(other) - 5} more" if len(other) > 5 else "")
        )
    return out


def problems(  # noqa: C901
    base: dict[str, str | None], head: dict[str, str | None], changed: list[str], author: str
) -> list[str]:
    """base/head: {record path: text or None}; changed: paths changed by the PR; -> problems."""
    out = []
    old_runs: dict[RunKey, dict[str, Any]] = {}
    new_runs: dict[RunKey, dict[str, Any]] = {}
    known: dict[str | None, dict[str, Any]] = {}
    for t in base.values():
        old_runs.update(runs_of(t))
    for t in head.values():
        new_runs.update(runs_of(t))
    for run in old_runs.values():
        for f in run.get("findings") or []:
            pr = f.get("upstream_pr") or {}
            if pr.get("url"):
                known[pr["url"]] = pr
    if author != BOT:
        for (b, s, rid), run in new_runs.items():
            old = old_runs.get((b, s, rid))
            if old != run and (old is None or same_user(old.get("contributor"), author)):  # another's run: reported below
                out += credit_problems(f"run {rid} of {b}/{s}", run, author, known)
    for p, t in base.items():
        others = [r for r in runs_of(t).values() if not same_user(r.get("contributor"), author)]
        now = head.get(p)
        if not others or not t or not now:
            continue
        old, new = top_fields(t), top_fields(now)
        out += [
            f"changes {k} of {p}, a record that holds another contributor's run"
            for k in sorted(set(old) | set(new))
            if old.get(k) != new.get(k) and not (k == "scene" and not old.get(k))
        ]
    for key, run in old_runs.items():
        owner = run.get("contributor")
        if same_user(owner, author):
            continue
        b, s, rid = key
        if key not in new_runs:
            out.append(f"removes run {rid} of {b}/{s} (contributor @{owner})")
        elif new_runs[key] != run and not (author == BOT and only_tracker_fields(run, new_runs[key])):
            out.append(f"changes the record of run {rid} of {b}/{s} (contributor @{owner})")
    for p in changed:
        parts = p.split("/")
        if len(parts) >= 5 and parts[0] == "contributions":
            key = (parts[1], parts[2], parts[3])
            if key in old_runs and not same_user(old_runs[key].get("contributor"), author):
                out.append(f"changes {p}, in the results of run {parts[3]} (contributor @{old_runs[key].get('contributor')})")
    return out


def read_change(root: Path, base: str) -> tuple[dict[str, str | None], dict[str, str | None], list[str]]:
    """What a pull request changes, against where it left the base branch.  -> ({record path: text or None} in the base, the
    same in the checkout, the changed paths)"""
    mb = git("merge-base", base, "HEAD", cwd=root).strip()
    # --no-renames: a moved file is listed at its old path too (by default git names only the new one)
    changed = git_paths("diff", "--name-only", "--no-renames", "-z", mb, "HEAD", cwd=root)
    paths = set(git_paths("ls-tree", "-r", "--name-only", "-z", mb, "--", "registry/progress", cwd=root))
    paths |= {p for p in changed if p.startswith("registry/progress/") and p.endswith(".json")}

    def at_base(p: str) -> str | None:
        try:
            return git("show", f"{mb}:{p}", cwd=root)
        except subprocess.CalledProcessError:
            return None

    def at_head(p: str) -> str | None:
        f = root / p
        return f.read_text(encoding="utf-8") if f.is_file() else None

    return {p: at_base(p) for p in paths}, {p: at_head(p) for p in paths}, changed


def mode_problems(root: Path, changed: list[str]) -> list[str]:
    """Changed results and records that git holds as something else than a file: a submodule checks out as an empty folder,
    which no other check sees, and breaks a recursive clone."""
    kinds = {"120000": "a symbolic link", "160000": "a submodule"}
    out, mine = [], set(changed)
    for entry in git_paths("ls-tree", "-r", "-z", "HEAD", "--", "contributions", "registry", cwd=root):
        mode, path = entry.split(" ", 1)[0], entry.split("\t", 1)[1]
        if path in mine and mode not in ("100644", "100755"):
            out.append(f"{path} is {kinds.get(mode, 'mode ' + mode)}; only regular files are accepted")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--base", required=True, help="the base branch's commit or ref")
    ap.add_argument("--author", required=True, help="the GitHub user who opened the PR")
    ap.add_argument("--override", action="store_true", help="a maintainer allowed it: report, do not fail")
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    base, head, changed = read_change(a.root, a.base)
    found = (
        problems(base, head, changed, a.author) + scope_problems(base, head, changed, a.author) + mode_problems(a.root, changed)
    )
    for x in found:
        print(f"{'warning' if a.override else 'error'}: {x}")
    if found and not a.override:
        print(
            "One run per pull request, sent by its contributor; a maintainer can allow an exception with the label "
            "'maintainer-override' (CONTRIBUTING.md).",
            file=sys.stderr,
        )
        return 1
    print(f"ownership: {len(found)} problem(s){' (overridden)' if found and a.override else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
