#!/usr/bin/env python3
"""Guard other contributors' results: a pull request may not remove a run, change a run's record or change files in a
run's results folder when that run (in the base branch) belongs to someone else.

    python3 tools/check_ownership.py --base origin/main --author <GitHub user of the PR> [--override]

A run belongs to its `contributor` (registry/progress/<benchmark>/<case slug>.json; GitHub user names ignore letter
case).  A file moved out of a results folder counts as removed from it.  Allowed without --override: your own runs; new runs; the PR tracker's own updates
(author github-actions[bot]) of `upstream_pr` fields only.  --override (a maintainer's "maintainer-override" label on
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

ROOT = Path(__file__).resolve().parent.parent
BOT = "github-actions[bot]"
TRACKED = {"state", "created_at", "merged_at", "closed_at", "author", "last_checked"}


def git(*args, cwd=ROOT) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


def git_paths(*args, cwd=ROOT) -> list[str]:
    """The paths a git command lists with -z: as they are, never quoted or split at a space."""
    return [p for p in git(*args, cwd=cwd).split("\0") if p]


def same_user(a, b) -> bool:
    """GitHub user names are compared without letter case."""
    return bool(a) and bool(b) and str(a).lower() == str(b).lower()


def slug(case_id) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(case_id)).strip("_") or "_"


def runs_of(text: str | None) -> dict:
    """A record file's text -> {(benchmark, case slug, run id): run}."""
    if not text:
        return {}
    try:
        doc = json.loads(text)
    except ValueError:
        return {}
    rec = doc if isinstance(doc, dict) else {}
    return {(rec.get("benchmark"), slug(rec.get("case")), r.get("id")): r for r in rec.get("runs") or []
            if isinstance(r, dict)}


def only_tracker_fields(old: dict, new: dict) -> bool:
    """The two runs differ only in upstream_pr fields the PR tracker writes."""
    def strip(run):
        run = json.loads(json.dumps(run))
        for f in run.get("findings") or []:
            pr = f.get("upstream_pr") or {}
            for k in TRACKED:
                pr.pop(k, None)
        return run
    return strip(old) == strip(new)


def problems(base: dict[str, str | None], head: dict[str, str | None], changed: list[str], author: str) -> list[str]:
    """base/head: {record path: text or None}; changed: paths changed by the PR; -> problems."""
    out = []
    old_runs, new_runs = {}, {}
    for p, t in base.items():
        old_runs.update(runs_of(t))
    for p, t in head.items():
        new_runs.update(runs_of(t))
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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", required=True, help="the base branch's commit or ref")
    ap.add_argument("--author", required=True, help="the GitHub user who opened the PR")
    ap.add_argument("--override", action="store_true", help="a maintainer allowed it: report, do not fail")
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    mb = git("merge-base", a.base, "HEAD", cwd=a.root).strip()
    # --no-renames: a moved file is listed at its old path too (by default git names only the new one)
    changed = git_paths("diff", "--name-only", "--no-renames", "-z", mb, "HEAD", cwd=a.root)
    paths = set(git_paths("ls-tree", "-r", "--name-only", "-z", mb, "--", "registry/progress", cwd=a.root))
    paths |= {p for p in changed if p.startswith("registry/progress/") and p.endswith(".json")}

    def at_base(p):
        try:
            return git("show", f"{mb}:{p}", cwd=a.root)
        except subprocess.CalledProcessError:
            return None

    def at_head(p):
        f = a.root / p
        return f.read_text(encoding="utf-8") if f.is_file() else None
    found = problems({p: at_base(p) for p in paths}, {p: at_head(p) for p in paths}, changed, a.author)
    for x in found:
        print(f"{'warning' if a.override else 'error'}: {x}")
    if found and not a.override:
        print("Only a run's contributor may change or remove it; a maintainer can allow it with the label "
              "'maintainer-override' (CONTRIBUTING.md).", file=sys.stderr)
        return 1
    print(f"ownership: {len(found)} problem(s){' (overridden)' if found and a.override else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
