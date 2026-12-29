#!/usr/bin/env python3
"""Merge the pull requests that only add a run, for the contributors a maintainer picked (.github/auto-merge.json).

    python3 tools/auto_merge.py check --repo OWNER/NAME [--main REF] [--pr N] [--out FILE]   decide; changes nothing
    python3 tools/auto_merge.py act --repo OWNER/NAME --plan FILE                            merge and comment

The list holds {"login": ..., "id": ...}: the numeric id decides (gh api users/LOGIN --jq .id), because a login that its
owner gives up can be taken by someone else.  An empty list switches automatic merging off.  Every other pull request
waits for a maintainer, as before.

`check` reads the open pull requests, oldest first, and stops at the first one to merge.  One is merged when
 - its author is on the list and it comes from the author's own fork, is no draft, has no label "hold" or
   "maintainer-override", and no maintainer's review asks for changes;
 - the checks that .github/rulesets/main.json requires passed on its last commit;
 - merged with the present main it passes tools/validate.py, tools/check_ownership.py, tools/check_upstream.py and a site
   build, all run from this checkout (main), never from the pull request: its files are only read;
 - it adds one new run; nobody else has an active run on the case; no upstream PR in it belongs to another finding; and
   a finding that a human verified has its upstream PR, or its correction was rejected (then there is none to send);
 - fewer than `per_day` pull requests of the author were merged in the last 24 hours.
A listed contributor's results that fail one of the last three points get one comment that says why.  `act` runs in a job
of its own, the only one that can write; it merges the exact commit that was checked, and only while main has not moved.
After a merge it closes the author's own "Claim: <benchmark> / <case>" issues for that case, if older than the pull request.
Used by .github/workflows/auto-merge.yml.  Needs git 2.38+, the network and $GITHUB_TOKEN.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_ownership as O

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.github.com"
MARK = "<!-- solvesim2real auto-merge -->"
SHA = re.compile(r"[0-9a-f]{40}")
CLAIM_TITLE = re.compile(r"^\s*Claim:\s*(?P<b>[^/]+?)\s*/\s*(?P<c>.+?)\s*$", re.I)  # as in site/build.py
HOLD, OVERRIDE = "hold", "maintainer-override"
MAINTAINERS = ("OWNER", "MEMBER", "COLLABORATOR")


class GitHub:
    def __init__(self, repo: str, token: str | None, opener: Callable[..., Any] = urllib.request.urlopen) -> None:
        self.repo, self.token, self.opener = repo, token, opener

    def __call__(self, method: str, path: str, body: dict[str, Any] | None = None) -> Any:  # noqa: ANN401  # JSON: object or list
        req = urllib.request.Request(  # noqa: S310  # the address starts with API, an https constant
            f"{API}/repos/{self.repo}/{path}",
            method=method,
            data=json.dumps(body).encode() if body else None,
            headers={
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "solvesim2real-auto-merge",
            },
        )
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        with self.opener(req, timeout=30) as r:
            data = r.read()
        return json.loads(data) if data else None

    def pages(self, path: str, key: str | None = None) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for n in range(1, 31):
            got = self("GET", f"{path}{'&' if '?' in path else '?'}per_page=100&page={n}")
            got = got[key] if key else got
            out += got
            if len(got) < 100:
                return out
        raise ValueError(f"{path}: more than 3000 entries")


def read_list(path: Path) -> tuple[set[int], int]:
    """-> (the ids of the picked contributors, merges a day for each).  A malformed file is an error, never a wider list."""
    doc = json.loads(path.read_text(encoding="utf-8"))
    people, per_day = doc["contributors"], doc["per_day"]
    for p in people:
        if type(p.get("id")) is not int or p["id"] <= 0 or not isinstance(p.get("login"), str) or not p["login"]:
            raise ValueError(
                f"{path.name}: a contributor needs a login and a numeric id (gh api users/LOGIN --jq .id), not {p!r}"
            )
    if type(per_day) is not int or per_day < 0:
        raise ValueError(f"{path.name}: per_day must be a whole number")
    return {p["id"] for p in people}, per_day


def required_checks(root: Path) -> set[tuple[str, int]]:
    """The checks that must pass before a merge, as (name, id of the app that reports it)."""
    doc = json.loads((root / ".github/rulesets/main.json").read_text(encoding="utf-8"))
    return {
        (c["context"], c["integration_id"])
        for r in doc["rules"]
        if r["type"] == "required_status_checks"
        for c in r["parameters"]["required_status_checks"]
    }


def held(pr: dict[str, Any], picked: set[int]) -> str | None:
    """Why a pull request is not for automatic merging at all, from what GitHub says about it."""
    author = pr.get("user") or {}
    labels = {x["name"] for x in pr.get("labels") or []}
    if author.get("id") not in picked:
        return "its author is not on the list"
    if pr["state"] != "open" or pr.get("draft"):
        return "it is closed or a draft"
    if labels & {HOLD, OVERRIDE}:
        return f"label {', '.join(sorted(labels & {HOLD, OVERRIDE}))}"
    if (((pr["head"].get("repo") or {}).get("owner")) or {}).get("id") != author["id"]:
        return "it does not come from its author's own fork"
    return None


def passed_checks(runs: list[dict[str, Any]]) -> set[tuple[str, int | None]]:
    """(name, app id) of the checks whose newest run succeeded: a label starts them again on the same commit."""
    newest = {}
    for c in sorted(runs, key=lambda c: c.get("id") or 0):
        newest[(c["name"], (c.get("app") or {}).get("id"))] = c
    return {k for k, c in newest.items() if c.get("status") == "completed" and c.get("conclusion") == "success"}


def review_asks_changes(reviews: list[dict[str, Any]]) -> bool:
    last = {}
    for r in reviews:  # oldest first; a comment does not replace an earlier verdict
        if r.get("author_association") in MAINTAINERS and r.get("state") in ("APPROVED", "CHANGES_REQUESTED", "DISMISSED"):
            last[(r.get("user") or {}).get("id")] = r["state"]
    return "CHANGES_REQUESTED" in last.values()


def pr_key(url: object) -> str:
    return str(url).strip().lower().rstrip("/")


def correction_rejected(finding: dict[str, Any]) -> bool:
    """The framework's review rejected the correction, so there is nothing to send upstream. Both fields must say so:
    tools/validate.py does not compare them."""
    correction = finding.get("correction") or {}
    return finding.get("status") == "correction_rejected" and correction.get("status") == "rejected"


def run_problems(
    base: dict[str, str | None],
    head: dict[str, str | None],
    changed: list[str],  # noqa: ARG001  # with base and head, what read_change() returns
    author: str,
    in_base: Callable[[str], bool],
) -> tuple[list[str], O.RunKey | None]:
    """What tools/check_ownership.py allows but a human should see. base, head: {record path: text}; in_base(folder): it
    exists on main. -> (problems, the one new run's (benchmark, case slug, run id))"""
    old: dict[O.RunKey, dict[str, Any]] = {}
    new: dict[O.RunKey, dict[str, Any]] = {}
    for texts, runs in ((base, old), (head, new)):
        for t in texts.values():
            runs.update(O.runs_of(t))
    touched = sorted((k for k in set(old) | set(new) if old.get(k) != new.get(k)), key=str)
    if len(touched) != 1 or touched[0] in old:
        return [
            "only a pull request that adds one new run is merged automatically; this one changes a merged run or its files"
        ], None
    key = touched[0]
    b, s, rid = key
    out = []
    if in_base(f"contributions/{b}/{s}/{rid}"):
        out.append(f"the results folder of run {rid} is already on main")
    for (b2, s2, r2), run in old.items():
        if (
            (b2, s2) == (b, s)
            and run.get("status") not in ("finished", "abandoned")
            and not O.same_user(run.get("contributor"), author)
        ):
            out.append(f"another contributor's run ({r2}) is active on this case")
    used = {
        pr_key(f["upstream_pr"]["url"])
        for run in old.values()
        for f in run.get("findings") or []
        if (f.get("upstream_pr") or {}).get("url")
    }
    for f in new[key].get("findings") or []:
        url = (f.get("upstream_pr") or {}).get("url")
        if url and pr_key(url) in used:
            out.append(f"finding {f.get('id')}: {url} already belongs to another finding")
        if url:
            used.add(pr_key(url))
        elif (f.get("human_verification") or {}).get("finding_real") is True and not correction_rejected(f):
            out.append(f"finding {f.get('id')} is recorded as verified by a human and has no upstream PR")
    return out, key


def merged_today(closed: list[dict[str, Any]], author_id: int, now: datetime.datetime) -> int:
    since = (now - datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    return sum((p.get("user") or {}).get("id") == author_id and (p.get("merged_at") or "") > since for p in closed)


def git(*args: str) -> str:
    return O.git("-c", "user.name=auto-merge", "-c", "user.email=auto-merge@localhost", *args, cwd=ROOT).strip()


def content_problems(pr: dict[str, Any], main: str) -> tuple[str, list[str], O.RunKey | None]:
    """Merge the pull request's commit with main in a folder of its own and check the result with this checkout's tools.
    -> ("ok" | "human" | "other": no results in it, problems, the new run)"""
    n, sha, author = pr["number"], pr["head"]["sha"], pr["user"]["login"]
    git("fetch", "-q", "--no-tags", "origin", f"refs/pull/{int(n)}/head")
    if git("rev-parse", "FETCH_HEAD") != sha:
        return "other", ["it was pushed to while it was read"], None
    try:
        tree = git("merge-tree", "--write-tree", main, sha).splitlines()[0]
    except subprocess.CalledProcessError as e:
        if e.returncode != 1:
            raise
        return "human", ["it conflicts with main: update the branch"], None
    commit = git("commit-tree", tree, "-p", main, "-p", sha, "-m", "check")
    changed = O.git_paths("diff", "--name-only", "--no-renames", "-z", main, commit, cwd=ROOT)
    if not any(p.startswith("registry/progress/") or (p.startswith("contributions/") and p.count("/") >= 4) for p in changed):
        return "other", ["it holds no results"], None
    with tempfile.TemporaryDirectory(prefix="ss2r-merge-") as tmp:
        root = Path(tmp).resolve() / "tree"
        git("worktree", "add", "-q", "--detach", str(root), commit)
        try:
            env = {k: v for k, v in os.environ.items() if k in ("PATH", "HOME", "GITHUB_TOKEN", "LANG", "LD_LIBRARY_PATH")}
            out = []
            for tool in (
                ["tools/check_ownership.py", "--base", main, "--author", author],
                ["tools/validate.py"],
                ["tools/check_upstream.py", "--base", main],
                ["site/build.py", "--no-cname", "--out", f"{tmp}/site"],
            ):
                r = subprocess.run(
                    [sys.executable, str(ROOT / tool[0]), *tool[1:], "--root", str(root)],
                    cwd=ROOT,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=600,
                    check=False,
                )
                if r.returncode:
                    lines = [x for x in r.stdout.splitlines() if x.startswith("error: ")]
                    out += [f"{tool[0]}: {x.removeprefix('error: ')}" for x in lines] or [
                        f"{tool[0]} failed (exit {r.returncode})"
                    ]
                    print(r.stderr[-2000:], file=sys.stderr)
                    break  # the later tools read what the earlier ones vouch for
            if out:
                return "human", out, None
            base, head, changed = O.read_change(root, main)
            problems, key = run_problems(base, head, changed, author, lambda d: bool(git("ls-tree", main, "--", d)))
            return ("human" if problems else "ok"), problems, key
        finally:
            git("worktree", "remove", "--force", str(root))


def comment(problems: list[str]) -> str:
    text = "\n".join(f"- {' '.join(str(p).split())[:400]}" for p in problems[:10]).replace("`", "'")
    more = f"\n- and {len(problems) - 10} more" if len(problems) > 10 else ""
    return (
        f"{MARK}\nThis pull request was not merged automatically; a maintainer will look at it.\n\n```text\n{text}{more}\n```\n\n"
        'It is read again after every push. The rules are in CONTRIBUTING.md, "Automatic merging".'
    )


def check(
    gh: GitHub, main: str, only: int | None = None, config: Path | None = None, now: datetime.datetime | None = None
) -> dict[str, Any]:
    """-> the plan: {"main", "merge": {"number", "sha", "title", "case"} or None, "comments": [{"number", "body"}]}"""
    plan: dict[str, Any] = {"main": main, "merge": None, "comments": []}
    picked, per_day = read_list(config or ROOT / ".github/auto-merge.json")
    if not picked:
        print("the list is empty: automatic merging is off")
        return plan
    need, closed = required_checks(ROOT), None
    prs = gh.pages("pulls?state=open&base=main&sort=created&direction=asc")
    for pr in prs:
        n, sha = pr["number"], pr["head"]["sha"]
        if only and n != only:
            continue
        why = held(pr, picked)
        if not why:
            passed = passed_checks(gh.pages(f"commits/{sha}/check-runs?filter=latest", "check_runs"))
            if not need or need - passed:
                why = "waits for: " + ", ".join(sorted(x for x, _ in need - passed))
        if not why and review_asks_changes(gh.pages(f"pulls/{n}/reviews")):
            why = "a review asks for changes"
        if why:
            print(f"#{n}: left alone: {why}")
            continue
        state, problems, key = content_problems(pr, main)
        if state == "ok":
            if closed is None:
                closed = gh("GET", "pulls?state=closed&base=main&sort=updated&direction=desc&per_page=100")
            if merged_today(closed, pr["user"]["id"], now or datetime.datetime.now(datetime.timezone.utc)) >= per_day:
                state, problems = "human", [f"{per_day} pull requests of this contributor were merged in the last 24 hours"]
        print(f"#{n}: {state}" + "".join(f"\n    {p}" for p in problems))
        if state == "human":
            plan["comments"].append({"number": n, "body": comment(problems)})
        elif state == "ok" and key:
            plan["merge"] = {"number": n, "sha": sha, "title": f"{key[0]} / {key[1]}: run {key[2]} (#{n})", "case": list(key[:2])}
            break  # main moves now: the next one is checked against the new main
    return plan


def say(gh: GitHub, n: int, body: str, only_edit: bool = False) -> None:
    """The one comment of this tool on a pull request: written once, then edited."""
    mine = [c for c in gh.pages(f"issues/{n}/comments") if c["user"]["login"] == O.BOT and c["body"].startswith(MARK)]
    if mine and mine[0]["body"].strip() != body.strip():
        gh("PATCH", f"issues/comments/{mine[0]['id']}", {"body": body})
    elif not mine and not only_edit:
        gh("POST", f"issues/{n}/comments", {"body": body})


def start(gh: GitHub, workflow: str, wait: float = 5.0) -> None:
    """A merge with the workflow's own token starts no workflow, so what follows it is started here."""
    for left in (2, 1, 0):
        try:
            gh("POST", f"actions/workflows/{workflow}/dispatches", {"ref": "main"})
            return
        except (urllib.error.URLError, TimeoutError, OSError):
            if not left:
                raise
            time.sleep(wait)


def close_claims(gh: GitHub, pr: dict[str, Any], benchmark: str, case: str) -> list[int]:
    """Close the claims that a merged run settles: the author's own, on this case, opened before the pull request (a later
    one is for a further run).  -> their numbers"""
    author, done = pr["user"], []
    for it in gh.pages(f"issues?state=open&creator={author['login']}"):
        m = CLAIM_TITLE.match(it["title"])
        if (
            not m
            or "pull_request" in it
            or it["user"]["id"] != author["id"]
            or it["number"] >= pr["number"]
            or (m["b"], O.slug(m["c"])) != (benchmark, case)
        ):
            continue
        n = it["number"]
        gh("PATCH", f"issues/{n}", {"state": "closed", "state_reason": "completed"})
        gh("POST", f"issues/{n}/comments", {"body": f"{MARK}\nClosing this claim: its run was merged in #{pr['number']}."})
        done.append(n)
    return done


def act(gh: GitHub, plan: dict[str, Any], config: Path | None = None) -> str:
    """Carry out a plan. -> what happened to its merge"""
    for c in plan["comments"]:
        say(gh, int(c["number"]), str(c["body"]))
    m = plan["merge"]
    if not m:
        return "nothing to merge"
    n, sha = int(m["number"]), str(m["sha"])
    if not SHA.fullmatch(sha):
        raise ValueError("the plan names no commit")
    if gh("GET", "git/ref/heads/main")["object"]["sha"] != plan["main"]:
        start(gh, "auto-merge.yml")
        return f"#{n}: main moved since the check; checking again"
    pr = gh("GET", f"pulls/{n}")
    why = held(pr, read_list(config or ROOT / ".github/auto-merge.json")[0])
    if not why and review_asks_changes(gh.pages(f"pulls/{n}/reviews")):
        why = "a review asks for changes"
    if why or pr["head"]["sha"] != sha or pr["base"]["ref"] != "main":
        return f"#{n}: changed since the check ({why or 'new commit or base'}); left for the next check"
    gh(
        "PUT",
        f"pulls/{n}/merge",
        {
            "merge_method": "squash",
            "sha": sha,
            "commit_title": str(m["title"])[:200],
            "commit_message": "Merged automatically (tools/auto_merge.py).",
        },
    )
    start(gh, "pages.yml")
    start(gh, "validate.yml")  # main as it is now, for the record and the badge
    start(gh, "auto-merge.yml")  # the next pull request, against the new main
    say(gh, n, f"{MARK}\nAll checks pass now; merged automatically.", only_edit=True)
    claims = close_claims(gh, pr, *m["case"])  # last: the merge stands and the site is built even if this fails
    return f"#{n}: merged at {sha}" + "".join(f"; closed claim #{c}" for c in claims)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("what", choices=("check", "act"))
    ap.add_argument("--repo", required=True, help="OWNER/NAME on GitHub")
    ap.add_argument("--main", default="origin/main", help="check: the main branch's commit (default: origin/main)")
    ap.add_argument("--pr", type=int, help="check: only this pull request")
    ap.add_argument("--config", type=Path, help="another list than .github/auto-merge.json, to try one")
    ap.add_argument("--out", type=Path, help="check: write the plan there (default: print it)")
    ap.add_argument("--plan", type=Path, help="act: the plan to carry out")
    a = ap.parse_args(argv)
    gh = GitHub(a.repo, os.environ.get("GITHUB_TOKEN") or None)
    if a.what == "act":
        if not a.plan:
            ap.error("act needs --plan")
        print(act(gh, json.loads(a.plan.read_text(encoding="utf-8")), a.config))
        return 0
    plan = json.dumps(check(gh, git("rev-parse", "--verify", f"{a.main}^{{commit}}"), a.pr, a.config))
    if a.out:
        a.out.write_text(plan + "\n", encoding="utf-8")
    else:
        print(plan)
    return 0


if __name__ == "__main__":
    sys.exit(main())
