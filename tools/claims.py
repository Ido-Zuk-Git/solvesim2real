#!/usr/bin/env python3
"""Keep the "Claim: <benchmark> / <case>" issues current: a claim nobody works on expires, and one person holds a few at most.

    python3 tools/claims.py --repo OWNER/NAME [--dry-run]

Closes an open claim when
 - it is older than EXPIRE_DAYS days, nobody has commented on it in that time (bots do not count), and its author has no
   open pull request for it: one that changes the case's progress record or results, or names the issue (#N); or
 - its author has more than MAX_OPEN open claims: the oldest MAX_OPEN stay, the newer ones are closed.
Reopening a claim counts as a new start.  Each closed claim gets one comment that says why and how to claim again.
--dry-run prints what it would close and changes nothing.
Used by .github/workflows/claims.yml, every day and when a claim is opened.  Needs the network and $GITHUB_TOKEN.
"""

from __future__ import annotations

import argparse
import datetime
import os
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_merge as M
import check_ownership as O

EXPIRE_DAYS, MAX_OPEN = 7, 5
MARK = "<!-- solvesim2real claims -->"


def when(text: str) -> datetime.datetime:
    return datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))


def open_claims(gh: M.GitHub) -> list[dict[str, Any]]:
    """The open claims, oldest first: {number, user, user_id, benchmark, case (slug), created}"""
    out = []
    for it in gh.pages("issues?state=open&sort=created&direction=asc"):
        m = M.CLAIM_TITLE.match(it["title"])
        if m and "pull_request" not in it:
            out.append(
                {
                    "number": it["number"],
                    "user": it["user"]["login"],
                    "user_id": it["user"]["id"],
                    "benchmark": m["b"],
                    "case": O.slug(m["c"]),
                    "created": when(it["created_at"]),
                }
            )
    return sorted(out, key=lambda c: c["number"])


def is_bot(user: dict[str, Any] | None) -> bool:
    return (user or {}).get("type") == "Bot" or str((user or {}).get("login") or "").endswith("[bot]")


def last_activity(gh: M.GitHub, claim: dict[str, Any]) -> datetime.datetime:
    """When the claim was opened, last reopened or last commented on by a person."""
    n = claim["number"]
    times: list[datetime.datetime] = [claim["created"]]
    times += [when(c["created_at"]) for c in gh.pages(f"issues/{n}/comments") if not is_bot(c.get("user"))]
    times += [when(e["created_at"]) for e in gh.pages(f"issues/{n}/events") if e.get("event") == "reopened"]
    return max(times)


def has_open_pr(gh: M.GitHub, claim: dict[str, Any], prs: list[dict[str, Any]]) -> bool:
    """The claim's author has an open pull request that names the claim or changes the case's record or results."""
    b, c = claim["benchmark"], claim["case"]
    for pr in prs:
        if (pr.get("user") or {}).get("id") != claim["user_id"]:
            continue
        if re.search(rf"#{claim['number']}\b|/issues/{claim['number']}\b", f"{pr.get('title')}\n{pr.get('body') or ''}"):
            return True
        if any(
            f["filename"] == f"registry/progress/{b}/{c}.json" or f["filename"].startswith(f"contributions/{b}/{c}/")
            for f in gh.pages(f"pulls/{pr['number']}/files")
        ):
            return True
    return False


def to_close(gh: M.GitHub, now: datetime.datetime) -> list[tuple[dict[str, Any], str]]:
    """-> [(claim, the comment that says why)].  Expired claims do not count towards the limit."""
    out: list[tuple[dict[str, Any], str]] = []
    held: dict[int, int] = {}
    prs: list[dict[str, Any]] | None = None
    for c in open_claims(gh):
        if now - c["created"] > datetime.timedelta(days=EXPIRE_DAYS) and now - last_activity(gh, c) > datetime.timedelta(
            days=EXPIRE_DAYS
        ):
            prs = gh.pages("pulls?state=open") if prs is None else prs
            if not has_open_pr(gh, c, prs):
                out.append(
                    (
                        c,
                        (
                            f"Closing this claim: for {EXPIRE_DAYS} days it had no comment and no open pull request, so it no "
                            "longer holds the case. Still working on it? Open a new claim. If your run stopped, you can still "
                            "submit what it found."
                        ),
                    )
                )
                continue
        held[c["user_id"]] = held.get(c["user_id"], 0) + 1
        if held[c["user_id"]] > MAX_OPEN:
            out.append(
                (
                    c,
                    (
                        f"Closing this claim: one contributor can hold {MAX_OPEN} open claims, and your {MAX_OPEN} older ones "
                        "are still open. Close one you are not working on, or finish a run, and claim this case again."
                    ),
                )
            )
    return out


def run(gh: M.GitHub, now: datetime.datetime, dry_run: bool = False) -> list[int]:
    """Close what has to be closed. -> the numbers"""
    closing = to_close(gh, now)
    for c, why in closing:
        print(f"#{c['number']} ({c['user']}, {c['benchmark']} / {c['case']}): {why}")
        if not dry_run:
            gh("POST", f"issues/{c['number']}/comments", {"body": f'{MARK}\n{why} The rules are in CONTRIBUTING.md, "Claims".'})
            gh("PATCH", f"issues/{c['number']}", {"state": "closed", "state_reason": "not_planned"})
    if closing and not dry_run:
        M.start(gh, "pages.yml")  # an issue closed with the workflow's own token does not rebuild the site
    return [c["number"] for c, _ in closing]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--repo", required=True, help="OWNER/NAME on GitHub")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    gh = M.GitHub(a.repo, os.environ.get("GITHUB_TOKEN") or None)
    n = len(run(gh, datetime.datetime.now(datetime.timezone.utc), a.dry_run))
    print(f"{n} claim(s) {'to close' if a.dry_run else 'closed'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
