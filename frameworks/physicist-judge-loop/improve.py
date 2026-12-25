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
PATH, creates the local branch improve/<run id>, copies the proposal to
frameworks/physicist-judge-loop/proposals/<run id>.md, stages it, and writes the PR title and body to
pjl/improvement_pr.md.  It does not commit, push or open anything: the user reviews the proposal, and opens the pull
request from their own account only if they choose to (the commands are printed).  Workspace and home-directory paths
are replaced by <workspace> and ~; read the proposal before you send it.
"""
from __future__ import annotations

import argparse
import datetime
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parent
RAW_WS = Path(os.path.abspath(__file__)).parent.parent
FW_ID = "physicist-judge-loop"


def _path_aliases(path: Path, *extra: Path | str | None) -> list[str]:
    """Every spelling of `path` (resolved, unresolved, via PWD, home/temp symlink or /private) that resolves to it,
    longest first so a shorter alias cannot match only part of a longer one."""
    real = path.resolve()
    cands = [real, Path(os.path.abspath(path)), *(Path(os.path.abspath(x)) for x in extra if x)]
    pwd = os.environ.get("PWD")
    if pwd and os.path.isabs(pwd):
        p_raw = Path(os.path.normpath(pwd))
        try:
            p_real = p_raw.resolve()
        except OSError:
            p_real = None
        if p_real:
            cands += [p_raw / b.relative_to(p_real) for b in list(cands) if b.is_relative_to(p_real)]
            for anc in (p_raw, *p_raw.parents):
                try:
                    if anc.resolve() == real:
                        cands.append(anc)
                        break
                except OSError:
                    pass
    prefixes = []
    for raw in (Path.home(), Path(tempfile.gettempdir()),
                *(Path(v) for k in ("HOME", "TMPDIR") if (v := os.environ.get(k)))):
        a = Path(os.path.abspath(raw))
        try:
            r = a.resolve()
        except OSError:
            continue
        if a != r:
            prefixes.append((r, a))
    out = {str(real).rstrip("/")} - {""}
    for c in cands:
        s = str(c)
        variants = [c] + ([Path(s[len("/private"):])] if s.startswith("/private/")
                          else [Path("/private" + s)] if s.startswith("/") else [])
        for pre_real, pre_raw in prefixes:
            for v in list(variants):
                if v.is_relative_to(pre_real):
                    variants.append(pre_raw / v.relative_to(pre_real))
                elif v.is_relative_to(pre_raw):
                    variants.append(pre_real / v.relative_to(pre_raw))
        for v in variants:
            try:
                if v.resolve() == real and (sv := str(v).rstrip("/")):
                    out.add(sv)
            except OSError:
                pass
    return sorted(out, key=len, reverse=True)


def scrub(t: str) -> str:
    for p in _path_aliases(WS, RAW_WS):
        t = t.replace(p, "<workspace>")
    for p in _path_aliases(Path.home()):
        t = t.replace(p, "~")
    return t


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
    r = git("switch", "-c", branch) if git("rev-parse", "--verify", "--quiet", "HEAD").returncode == 0 else \
        git("checkout", "-b", branch)
    if r.returncode != 0:
        sys.exit(f"improve.py: could not create {branch}: {r.stderr.strip()}")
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
    print(f'  git -C {repo} commit -m "Improvement proposal from run {a.run_id}" && git -C {repo} push -u origin {branch}')
    print("  then open the pull request from your account with the text in pjl/improvement_pr.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
