#!/usr/bin/env python3
"""Track the upstream pull requests of every fix in the registry (stdlib only; GitHub REST API, read-only).

    python3 tools/track_prs.py [--dry-run] [--all] [--root DIR]
    python3 tools/track_prs.py --check-url https://github.com/OWNER/REPO/pull/N     one PR, printed, nothing written

For each finding in registry/progress/*/*.json with upstream_pr.url, GET /repos/OWNER/REPO/pulls/N and set
upstream_pr.state (open | merged | closed), created_at, merged_at, closed_at and author (the PR's GitHub user);
last_checked is the time of the change.  created_at lets tools/validate.py check that the PR was opened after the human
verified the correction (framework contract).  A record is rewritten only when one of these changed, so a scheduled run
with nothing new leaves the tree clean.  Merged PRs are final and skipped unless --all.  Unauthenticated by default (60
requests per hour per IP); with $GITHUB_TOKEN set it is sent as a bearer token (the Actions token allows 1000 per hour).
The token is only read, never printed.  Exit codes: 0 ok (changes or not), 1 some PRs could not be read (the others are
still updated).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ss2r_registry as R

API = os.environ.get("GITHUB_API_URL", "https://api.github.com")
URL_RE = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)/pull/([0-9]+)$")


def fetch_pr(url: str, token: str | None = None, opener: Callable[..., Any] = urllib.request.urlopen) -> dict[str, Any]:
    """-> {state, created_at, merged_at, closed_at, author} of a GitHub PR URL."""
    m = URL_RE.match(url)
    if not m:
        raise ValueError(f"not a GitHub pull request URL: {url}")
    owner, repo, n = m.groups()
    req = urllib.request.Request(  # noqa: S310  # API: GitHub's own address
        f"{API}/repos/{owner}/{repo}/pulls/{n}",
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "solvesim2real-pr-tracker",
        },
    )
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with opener(req, timeout=30) as r:
        d = json.loads(r.read().decode("utf-8"))
    return parse_pr(d)


def parse_pr(d: dict[str, Any]) -> dict[str, Any]:
    merged_at = d.get("merged_at")
    state = "merged" if merged_at else ("closed" if d.get("state") == "closed" else "open")
    return {
        "state": state,
        "created_at": d.get("created_at"),
        "merged_at": merged_at,
        "closed_at": d.get("closed_at") if state != "open" else None,
        "author": (d.get("user") or {}).get("login"),
    }


def update(
    reg: R.Registry,
    get: Callable[[str], dict[str, Any]],
    all_prs: bool = False,
    dry_run: bool = False,
    now: str | None = None,
    out: Callable[[str], object] = print,
) -> tuple[int, int]:
    """Update every record through get(url) -> parse_pr result. Returns (records changed, PRs that failed)."""
    now = now or datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
    changed_files, failed = 0, 0
    for key, rec in sorted(reg.progress.items()):
        changed = False
        for run in rec.get("runs", []):
            for fx in run.get("findings", []):
                pr = fx.get("upstream_pr")
                if not pr or not pr.get("url") or (pr.get("state") == "merged" and not all_prs):
                    continue
                try:
                    new = get(pr["url"])
                except (urllib.error.URLError, ValueError, TimeoutError, OSError) as e:
                    out(f"{pr['url']}: could not read ({e})")
                    failed += 1
                    continue
                diff = {k: v for k, v in new.items() if pr.get(k) != v}
                if diff:
                    out(
                        f"{reg.rel(reg.progress_files[key])} {fx['id']}: {pr['url']}: "
                        + ", ".join(f"{k} {pr.get(k)!r} -> {v!r}" for k, v in diff.items())
                    )
                    pr.update(new)
                    pr["last_checked"] = now
                    changed = True
        if changed:
            changed_files += 1
            if not dry_run:
                R.dump_json(reg.progress_files[key], rec)
    return changed_files, failed


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--root", type=Path, default=R.ROOT)
    ap.add_argument("--dry-run", action="store_true", help="print the changes, write nothing")
    ap.add_argument("--all", action="store_true", help="also re-check merged PRs")
    ap.add_argument("--check-url", help="read one PR and print its state; nothing is written")
    a = ap.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN") or None
    if a.check_url:
        try:
            print(json.dumps(fetch_pr(a.check_url, token), indent=1))
        except (urllib.error.URLError, ValueError, TimeoutError, OSError) as e:
            print(f"{a.check_url}: could not read ({e})", file=sys.stderr)
            return 1
        return 0
    reg = R.Registry(a.root).load(frameworks=False)
    n, failed = update(reg, lambda u: fetch_pr(u, token), all_prs=a.all, dry_run=a.dry_run)
    print(f"{n} record(s) {'would change' if a.dry_run else 'changed'}; {failed} PR(s) could not be read")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
