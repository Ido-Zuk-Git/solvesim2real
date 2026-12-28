#!/usr/bin/env python3
"""improve.py: at the end of a run, collect what it taught about this framework into one improvement proposal, the text
of an issue at SolveSim2Real (the framework contract's last step).

    python3 pjl/improve.py [--run-id ID] [--contributor GITHUB_USER] [--suggestion "TEXT" ...] [--no-ask] [--out FILE]
    python3 pjl/improve.py --recheck [--out FILE]      after editing the proposal, right before sending it

Run from the workspace root by the orchestrator when the loop stops (or the user stops it).  Collects:
  (a) the lessons of pjl/lessons.md, without their case and fix ids (generalised rules only);
  (b) every 'framework_feedback:' line of the roles' final messages (pjl/logs/<role>-NN.txt) that is not 'none';
  (c) the first line of every BLOCKED.md (pjl/scout/, cases, fixes), which usually names a tool or instruction defect;
  (d) the user's own suggestions: asked on a terminal ("What should change in the framework?"), or --suggestion.
Writes the proposal to pjl/improvement.md (or --out) for the user to read and edit, and prints the command that opens the
issue.  It sends nothing: the user opens the issue from their own account, or tells the orchestrator to, only if they
choose to.  An issue is public at once and no check runs before that, so read the text first.  Workspace and
home-directory paths are replaced by <workspace> and ~, credentials by <removed: kind>; names (@name) and links to issues
and pull requests are set as code, so that the issue notifies nobody.  --recheck does the same to the edited text, and
exits 1 when it had to change something: read it again, then send.  It cannot see case data or people's names.
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = HERE.parent
RAW_WS = Path(os.path.abspath(__file__)).parent.parent
FW_ID = "physicist-judge-loop"
GITHUB = "Ido-Zuk-Git/solvesim2real"  # where the issue goes
MAX_CHARS = 65536  # of an issue on GitHub
sys.path.insert(0, str(HERE / "lib"))
from leaks import redact  # noqa: E402
from paths import path_aliases  # noqa: E402


def scrub(t: str) -> str:
    for p in path_aliases(WS, RAW_WS):
        t = t.replace(p, "<workspace>")
    for p in path_aliases(Path.home()):
        t = t.replace(p, "~")
    return redact(t)[0]


_CODE = re.compile(r"(?<![\\`])(`+)(?!`).+?(?<!`)\1(?!`)")
_PING = re.compile(
    r"(?P<gh>https?://(?:www\.)?github\.com/[^\s)>\]]+/(?:pull|issues|commit|discussions)/[^\s)>\]]*[\w/])"
    r"|(?P<url>https?://[^\s)>\]]+)"
    r"|(?P<name>(?<![\w./-])@[A-Za-z0-9][A-Za-z0-9-]*(?:/[\w.-]+)?|(?<![\w&])(?:[\w.-]+/[\w.-]+)?#\d+\b)"
)
_TAG = re.compile(r"(?<!\\)<(?=[A-Za-z/])")  # GitHub drops <workspace> as an unknown HTML tag


def as_issue(text: str) -> str:
    """Markdown that reads on GitHub as it does here and notifies nobody: outside code, < and a lone ` are escaped, and
    names and links to issues or pull requests are set as code.  Doing it twice changes nothing."""

    def prose(t: str) -> str:
        t = re.sub(r"(?<!\\)`", r"\\`", t)  # a backtick without its pair would pair with one added here
        t = _PING.sub(lambda m: m[0] if m["url"] else f"`{m[0]}`", t)
        out, at = [], 0
        for m in _CODE.finditer(t):
            out += [_TAG.sub(r"\\<", t[at : m.start()]), m[0]]
            at = m.end()
        return "".join(out) + _TAG.sub(r"\\<", t[at:])

    def line_(t: str) -> str:
        out, at = [], 0
        for m in _CODE.finditer(t):
            out += [prose(t[at : m.start()]), m[0]]
            at = m.end()
        return "".join(out) + prose(t[at:])

    out, fence = [], False
    for t in text.split("\n"):
        mark = t.lstrip().startswith(("```", "~~~"))
        out.append(t if fence or mark else line_(t))
        fence ^= mark
    return "\n".join(out)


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
        for m in re.finditer(
            r"^\s*\**framework_feedback\**\s*:\s*(.+)$", t.read_text(encoding="utf-8", errors="replace"), re.M | re.I
        ):
            v = m.group(1).strip()
            if len(v) > 1 and v[0] == v[-1] and v[0] in "`'\"" and v.count(v[0]) == 2:  # the whole answer is quoted
                v = v[1:-1].strip()
            if v.lower().strip("`'\"*. ") not in ("", "none", "nothing", "n/a"):
                out.append(f"{v} ({t.stem.rsplit('-', 1)[0]})")
    return out


def blocked() -> list[str]:
    out = []
    for b in sorted(
        list(HERE.glob("scout/BLOCKED.md")) + list(HERE.glob("cases/*/BLOCKED.md")) + list(HERE.glob("fixes/*/BLOCKED.md"))
    ):
        first = next(
            (
                line.strip()
                for line in b.read_text(encoding="utf-8", errors="replace").splitlines()
                if line.strip() and not line.startswith("#")
            ),
            "",
        )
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


def run_day() -> str:
    """The day of the first launch in logs/launches.jsonl, else today (the same day export.py uses)."""
    days = []
    f = HERE / "logs" / "launches.jsonl"
    if f.is_file():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                start = json.loads(line).get("start")
            except (ValueError, AttributeError):
                continue
            if isinstance(start, str) and len(start) >= 10:
                days.append(start[:10])
    return min(days) if days else datetime.date.today().isoformat()  # noqa: DTZ011  # the user's day


def default_run_id(contributor: str | None = None) -> str:
    return f"{run_day()}-{contributor or 'anonymous'}-r1"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--run-id", help="default: <first launch day>-<contributor>-r1 (contributor defaults to anonymous)")
    ap.add_argument("--contributor", help="your GitHub user name; included in the default run id (default: anonymous)")
    ap.add_argument("--suggestion", action="append", default=[], help="a suggestion of yours (repeatable)")
    ap.add_argument("--no-ask", action="store_true", help="do not ask for suggestions")
    ap.add_argument("--out", type=Path, default=HERE / "improvement.md")
    ap.add_argument("--recheck", action="store_true", help="only clean the edited proposal again; exit 1 when that changed it")
    a = ap.parse_args(argv)
    if a.contributor and not re.fullmatch(r"[A-Za-z0-9._-]+", a.contributor):
        sys.exit("improve.py: --contributor may hold only letters, digits, . _ -")
    a.run_id = a.run_id or default_run_id(a.contributor)
    if not re.fullmatch(r"[A-Za-z0-9._-]+", a.run_id):
        sys.exit("improve.py: --run-id may hold only letters, digits, . _ -")
    if a.recheck:
        return recheck(a.out)
    les, fb, bl = lessons(), feedback(), blocked()
    mine = a.suggestion + ask_user(a.no_ask)
    found = re.search(r'"version":\s*"([^"]+)"', (HERE / "framework.json").read_text())
    version = found.group(1) if found else "?"

    def sect(title: str, items: list[str], empty: str) -> str:
        return f"## {title}\n" + ("".join(f"- {i}\n" for i in items) if items else f"{empty}\n")

    body = (
        f"# Improvement proposal: {FW_ID} {version}, run {a.run_id}\n\n"
        "Collected by pjl/improve.py at the end of a run. General rules and defects only; no simulation data.\n\n"
        + sect("Lessons (pjl/lessons.md, generalised)", les, "none")
        + "\n"
        + sect("Framework feedback from the roles", fb, "none")
        + "\n"
        + sect("Blocked steps", bl, "none")
        + "\n"
        + sect("Suggestions from the user", mine, "none")
        + "\n"
        + "## Proposed changes\n<!-- For each item above worth acting on: the change to a role file or tool, or 'discuss'. -->\n"
    )
    clean = as_issue(scrub(body))
    a.out.write_text(clean, encoding="utf-8")  # also when it is too long: the user shortens this file
    if len(clean) > MAX_CHARS:
        sys.exit(
            f"improve.py: {a.out} has {len(clean)} characters, an issue holds {MAX_CHARS}: shorten it, then run "
            f"python3 pjl/improve.py --recheck --out {shlex.quote(os.path.relpath(a.out))}"
        )
    n = len(les) + len(fb) + len(bl) + len(mine)
    print(f"proposal: {a.out} ({n} items: {len(les)} lessons, {len(fb)} feedback, {len(bl)} blocked, {len(mine)} yours)")
    title = f"Improvement: {FW_ID} {version}, run {a.run_id}"
    out = shlex.quote(os.path.relpath(a.out))
    print(
        "Nothing was sent. Read it, fill in 'Proposed changes', and take out anything about the case or a person: an issue is "
        "public at once. If you want to send it, from your account:"
    )
    print(
        f"  python3 pjl/improve.py --recheck --out {out} && gh issue create --repo {GITHUB} "
        f"--title {shlex.quote(title)} --body-file {out}"
    )
    print(f"  or, without gh, paste it into https://github.com/{GITHUB}/issues/new?template=improvement-proposal.md")
    return 0


def recheck(path: Path) -> int:
    """Clean the proposal as the user edited it. -> 1 when something had to change, so that it is read again"""
    if not path.is_file():
        sys.exit(f"improve.py: no proposal at {path}; run improve.py without --recheck first")
    old = path.read_text(encoding="utf-8")
    new = as_issue(scrub(old))
    if len(new) > MAX_CHARS:
        sys.exit(f"improve.py: {path} has {len(new)} characters, an issue holds {MAX_CHARS}: shorten it")
    if new == old:
        print(f"{path}: nothing to take out")
        return 0
    path.write_text(new, encoding="utf-8")
    lines = [i for i, (x, y) in enumerate(zip(old.split("\n"), new.split("\n"), strict=False), 1) if x != y]
    print(
        f"improve.py: {path}: cleaned line(s) {', '.join(map(str, lines[:20])) or '?'}; read it again, then send it",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    sys.exit(main())
