#!/usr/bin/env python3
"""improve.py: at the end of a run, collect what it taught about this framework into one improvement proposal, and
prepare a pull request to SolveSim2Real (the framework contract's last step).

    python3 pjl/improve.py --repo PATH [--run-id ID] [--suggestion "TEXT" ...] [--no-ask] [--out FILE]

Run from the workspace root by the orchestrator when the loop stops (or the user stops it).  Collects:
  (a) the lessons of pjl/lessons.md, without their case and fix ids (generalised rules only);
  (b) every 'framework_feedback:' line of the roles' final messages (pjl/logs/<role>-NN.txt) that is not 'none';
  (c) the first line of every BLOCKED.md (pjl/scout/, cases, fixes), which usually names a tool or instruction defect;
  (d) the user's own suggestions: asked on a terminal ("What should change in the framework?"), or --suggestion.
Writes the proposal to pjl/improvement.md (or --out) for the user to read and edit, then, in the SolveSim2Real checkout
PATH, creates the local branch improve/<run id> from the repository's main branch (upstream/main, else origin/main, else
main; so that an exported run on your current branch stays out of it: results and proposals are separate pull requests), copies the proposal to
frameworks/physicist-judge-loop/proposals/<run id>.md, stages it, and writes the PR title and body to
pjl/improvement_pr.md.  It does not commit, push or open anything: the user reviews the proposal, and opens the pull
request from their own account only if they choose to (the commands are printed).  Workspace and home-directory paths
are replaced by <workspace> and ~, credentials by <removed: kind>; read the proposal before you send it.
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parent
RAW_WS = Path(os.path.abspath(__file__)).parent.parent
FW_ID = "physicist-judge-loop"
sys.path.insert(0, str(HERE / "lib"))
from checkout import main_ref   # noqa: E402
from leaks import redact   # noqa: E402
from paths import path_aliases   # noqa: E402


def scrub(t: str) -> str:
    for p in path_aliases(WS, RAW_WS):
        t = t.replace(p, "<workspace>")
    for p in path_aliases(Path.home()):
        t = t.replace(p, "~")
    return redact(t)[0]


def lessons() -> list[str]:
    f = HERE / "lessons.md"
    out = []
    for line in f.read_text(encoding="utf-8").splitlines() if f.is_file() else []:
        if not line.startswith("- ") or line.startswith("- ~~"):
            continue
        parts = [p.strip() for p in line[2:].split("|")]
        if len(parts) >= 3:  # rule | role | verdict | id  ->  rule (role, verdict)
            out.append(f"{parts[0]} ({parts[1]}, after {parts[2]})")
        elif parts and parts[0]:
            out.append(parts[0])
    return out


def feedback() -> list[str]:
    out = []
    for t in sorted((HERE / "logs").glob("*-[0-9][0-9].txt")):
        for m in re.finditer(r"^\s*\**framework_feedback\**\s*:\s*(.+)$", t.read_text(encoding="utf-8", errors="replace"),
                             re.M | re.I):
            v = m.group(1).strip().strip("`'\"")
            if v and v.lower().rstrip(".") not in ("none", "nothing", "n/a"):
                out.append(f"{v} ({t.stem.rsplit('-', 1)[0]})")
    return out


def blocked() -> list[str]:
    out = []
    for b in sorted(list(HERE.glob("scout/BLOCKED.md")) + list(HERE.glob("cases/*/BLOCKED.md")) + list(HERE.glob("fixes/*/BLOCKED.md"))):
        first = next((l.strip() for l in b.read_text(encoding="utf-8", errors="replace").splitlines()
                      if l.strip() and not l.startswith("#")), "")
        if first:
            out.append(f"{first} ({b.parent.relative_to(HERE).as_posix()})")
    return out


def ask_user(no_ask: bool) -> list[str]:
    if no_ask or not sys.stdin.isatty():
        return []
    print("What should change in the framework (instructions, tools, the order of the roles, anything)?")
    print("One suggestion per line; an empty line ends.")
    out = []
    while True:
        try:
            line = input("> ").strip()
        except EOFError:
            break
        if not line:
            break
        out.append(line)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", type=Path, help="your SolveSim2Real checkout (omit to only write the proposal)")
    ap.add_argument("--run-id", default=datetime.date.today().isoformat() + "-r1")
    ap.add_argument("--suggestion", action="append", default=[], help="a suggestion of yours (repeatable)")
    ap.add_argument("--no-ask", action="store_true", help="do not ask for suggestions")
    ap.add_argument("--out", type=Path, default=HERE / "improvement.md")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.run_id):
        sys.exit("improve.py: --run-id may hold only letters, digits, . _ -")
    les, fb, bl = lessons(), feedback(), blocked()
    mine = a.suggestion + ask_user(a.no_ask)
    version = re.search(r'"version":\s*"([^"]+)"', (HERE / "framework.json").read_text()).group(1)
    sect = lambda title, items, empty: f"## {title}\n" + ("".join(f"- {scrub(i)}\n" for i in items) if items else f"{empty}\n")
    body = (f"# Improvement proposal: {FW_ID} {version}, run {a.run_id}\n\n"
            "Collected by pjl/improve.py at the end of a run. General rules and defects only; no simulation data.\n\n"
            + sect("Lessons (pjl/lessons.md, generalised)", les, "none") + "\n"
            + sect("Framework feedback from the roles", fb, "none") + "\n"
            + sect("Blocked steps", bl, "none") + "\n"
            + sect("Suggestions from the user", mine, "none") + "\n"
            + "## Proposed changes\n<Edit: for each item above worth acting on, the change to a role file or tool, or "
              "'discuss'.>\n")
    a.out.write_text(body, encoding="utf-8")
    n = len(les) + len(fb) + len(bl) + len(mine)
    print(f"proposal: {a.out} ({n} items: {len(les)} lessons, {len(fb)} feedback, {len(bl)} blocked, {len(mine)} yours)")
    if not a.repo:
        return 0
    repo = a.repo.resolve()
    if not (repo / "frameworks" / FW_ID / "framework.json").is_file():
        sys.exit(f"improve.py: {repo} is not a SolveSim2Real checkout")
    branch = f"improve/{a.run_id}"
    git = lambda *x: subprocess.run(["git", "-C", str(repo), *x], capture_output=True, text=True)
    if git("rev-parse", "--verify", "--quiet", branch).returncode == 0:
        sys.exit(f"improve.py: branch {branch} already exists in {repo}; use another --run-id")
    start = main_ref(repo)
    r = git("switch", "--no-track", "-c", branch, start) if start else git("checkout", "-b", branch)
    if r.returncode != 0:
        sys.exit(f"improve.py: could not create {branch}: {r.stderr.strip()}\nCommit the run you exported on its own branch "
                 "first (results and proposals are separate pull requests), then run this again.")
    dest = repo / "frameworks" / FW_ID / "proposals" / f"{a.run_id}.md"
    dest.write_text(body, encoding="utf-8")
    git("add", str(dest.relative_to(repo)))
    pr = (f"Improve {FW_ID}: proposal from run {a.run_id}\n\n"
          f"Adds `frameworks/{FW_ID}/proposals/{a.run_id}.md`: {len(les)} lessons, {len(fb)} framework_feedback notes, "
          f"{len(bl)} blocked steps and {len(mine)} suggestions collected at the end of a run (framework {version}).\n"
          "Generalised; no simulation-specific data. See CONTRIBUTING.md, path 2.\n")
    (HERE / "improvement_pr.md").write_text(pr, encoding="utf-8")
    print(f"prepared in {repo}: branch {branch}, staged {dest.relative_to(repo)}; PR text: {HERE / 'improvement_pr.md'}")
    print("Nothing was committed, pushed or opened. If you want to send it, after reading it:")
    print(f'  git -C {repo} commit -m "Improvement proposal from run {a.run_id}" -- {dest.relative_to(repo)} && git -C {repo} push -u origin {branch}')
    print("  then open the pull request from your account with the text in pjl/improvement_pr.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
