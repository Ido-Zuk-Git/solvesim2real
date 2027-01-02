#!/usr/bin/env python3
"""export.py: turn this workspace's Physicist–Judge Loop run into a SolveSim2Real progress record (findings, in the
form of the framework contract) and a results folder.

    python3 pjl/export.py --repo PATH --benchmark ID --case CASE_ID [--run-id ID] [--contributor GITHUB_USER]
                          [--replace] [--force] [--ended]
                          [--verifier GITHUB_USER] [--orchestrator CLI:MODEL | --orchestrator human]
                          [--pr FIX_ID=URL ...] [--cost FIX_ID=PCT ...] [--omit PATH ...] [--record-only] [--record-out FILE]
                          [--workspace DIR]

Run from the workspace root.  Reads only small text files: pjl/logs/launches.jsonl (and the names of transcripts that
have no launch line: a launch still running, or one whose launcher was stopped), sim/version.json, UPLIFT.md,
pjl/candidates*.md, pjl/cases/*/{case.md,ruling.md,verdict.md,review.md,WITHDRAWN.md,BLOCKED.md},
pjl/fixes/*/{fix.md,fix_review.md,send_verdict.md,BLOCKED.md}, pjl/agent_choice.json and .solvesim2real.json.

One finding per case.  Contract fields: the explanation is cases/<case>/explanation.html; the before/after video is
the fix's evidence/key.mp4 (made with the correction) or, before there is one, the case's (made with the demo
correction); the human verification is verdict.md (finding real: ACCEPT) and the fix's send_verdict.md (correction may
be sent: SEND), optionally naming the verifier with --verifier; --pr is refused for a fix without SEND.  A human
decision is recorded to the day: the file's `date: YYYY-MM-DD` line when it has one, else the day the file was last
written.  A fix's run-time cost (cost_pct) is read from the line cost.py printed: the fix's evidence/cost.md, else
`## cost` of fix.md; --cost gives it for a fix measured another way.  The free-text reason of a verdict is not published
(the record has `ACCEPT <id> | BASE no`, no note).
Times are written in UTC; launch costs are not exported.  The run id defaults to <first day>-<contributor>-r1; a run
of the same id recorded under another contributor is not replaced (--replace for your own).  --benchmark and --case
must match the workspace's SIMULATION.json (--force to override).  Candidates, rulings and the Reviewer's F1-F5 go to
framework_detail.  Writes, in the SolveSim2Real checkout PATH (a branch of your fork):
  registry/progress/<benchmark>/<case slug>.json   the record; the run with the same id is replaced, others are kept
  contributions/<benchmark>/<case slug>/<run id>/  the results (unless --record-only), only what a reader needs to
      check the finding and the fix: per case case.md, ruling.md, review.md, explanation.html, demo.diff, base.diff,
      evidence/key.mp4 and verdict.md; per fix fix.md, fix.diff, send.diff, current.diff, fix_review.md, evidence/key.mp4 and
      send_verdict.md; plus every file of the case and fix folders that these cite (by path, by a unique file name, by
      its folder written as a path, e.g. `evidence/traces/` or `evidence/`, or by a glob), and what those cite in turn.
      A file reached only through its folder or a glob is left
      out when it is a byte-identical copy of a file already kept.  The verdict files keep only their verdict lines and
      the date (the human's other words stay private).  Never copied: runs/, transcripts and the launch log, history.md,
      lessons.md, candidates, generated pages, raw state logs, files over 3 MB (listed in LINKS.md, where you add a URL
      for each one you host elsewhere), the camera-angle videos (evidence/angles/*.mp4, which the card shows and case.md's
      command makes again; one that explanation.html shows or links to is kept) and anything under an --omit path; a kept
      file's mention of an omitted path is marked "(not included)". Lines crediting an agent tool ("Generated with ...",
      "Co-Authored-By: ...") are dropped, and the human's free-text reasons are left out wherever a file quotes a
      verdict. When nothing is to be published yet (only candidates), no folder is written and results_dir is null.
The agent of each phase comes from the launch log (the model as the agent CLI resolved it, from the first line of the
role's transcript, when that line names it); the orchestrator from pjl/agent_choice.json or --orchestrator.  A launch
without a launch line (its launcher was stopped) is recorded without a duration.  The run is "finished" when every
finding has reached an end (sent, rejected, not a bug, withdrawn, stopped) and nothing is running.  A run you stop for
good before that (for example after the Scout) is "active", which keeps its case taken, unless you say --ended: then it
is "finished", its findings keep the state they reached, and a launch that was cut off counts as failed.  In copied text the
workspace path becomes <workspace>, any other path under your home directory becomes <its last part>, and a path under
/tmp becomes <tmp>/<its last part>.  A credential (an API key, an access token, a private key) becomes <removed: kind>, and
the files it was in are listed; check a video's frames and a picture yourself.
Then run `python3 tools/validate.py` in PATH and open the pull request (CONTRIBUTING.md), from a branch that holds this
run and nothing else: the commands are printed, nothing is committed.
"""

from __future__ import annotations

import argparse
import collections
import datetime
import fnmatch
import hashlib
import json
import math
import os
import re
import shlex
import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

FW = Path(__file__).resolve().parent  # this framework's files (framework.json)
HERE = FW  # the workspace's pjl/ (set by --workspace)
WS = HERE.parent
RAW_WS = Path(os.path.abspath(__file__)).parent.parent
sys.path.insert(0, str(FW / "lib"))
from checkout import main_ref  # noqa: E402
from leaks import redact  # noqa: E402
from paths import path_aliases  # noqa: E402

MAX_FILE = 3_000_000
SKIP_DIRS = {"runs", "held", "__pycache__", ".git"}  # held/: versions the human held (hold.py)
SKIP_FILES = {"card.html", "send_card.html", "explanation_inlined.html", "improvement.md", "improvement_pr.md", "hold.md"}
SKIP_SUFFIX = (".npz", ".npy", ".pkl", ".gz", ".bin", ".h5", ".hdf5")  # raw state logs and model dumps stay local
PROGRAM_TO_AGENT = {"claude": "claude-code", "codex": "codex"}
SITE_BASE = "https://solvesim2real.com"


def finding_page_urls(benchmark: str, case_id: str, run_id: str, findings: list[dict[str, Any]]) -> list[tuple[str, str]]:
    """Expected live solvesim2real.com finding-page URLs for exported findings that have an explanation or videos."""
    case_slug = slug(case_id)
    return [
        (f["id"], f"{SITE_BASE}/sim/{benchmark}/{case_slug}/{run_id}/{f['id']}.html")
        for f in findings
        if f.get("explanation") or f.get("videos")
    ]


def sections(path: Path) -> dict[str, str]:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {}
    parts = re.split(r"^##[ \t]+(\w+)[ \t]*$", text, flags=re.M)
    return {parts[i].lower(): parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}


def first_line(d: dict[str, str], k: str) -> str | None:
    return next((line.strip() for line in d.get(k, "").splitlines() if line.strip()), None)


def iso_mtime(p: Path) -> str:
    return datetime.datetime.fromtimestamp(p.stat().st_mtime).astimezone().isoformat(timespec="seconds")


DATE_LINE = re.compile(r"^date:\s*(\d{4}-\d{2}-\d{2})\s*$", re.I)


def decision_day(f: Path, lines: list[str]) -> str:
    """A human decision is recorded to the day: the file's `date: YYYY-MM-DD` line, else the day it was last written."""
    return next((m.group(1) for m in map(DATE_LINE.match, lines) if m), None) or iso_mtime(f)[:10]


VERDICT_LINE = re.compile(r"^(ACCEPT|REJECT)\s+\S+|^STOP$")
SEND_LINE = re.compile(r"^(SEND|HOLD)\s+\S+")


REASON = re.compile(r"^((?:ACCEPT|REJECT|SEND|HOLD)\s+\S+(?:\s*\|\s*BASE\s+(?:yes|no))?)\s*:.*$")
REASON_PLACEHOLDER = "(the human's reason, not published)"
DISTINCTIVE_WORDS = 2  # a reason of this many words is taken out wherever it stands: rather too much than published
# a verdict on a case or fix, wherever a line quotes it: `ACCEPT <id> | BASE no`, **REJECT <id>**, "HOLD <id>", BASE no
VERDICT_QUOTE = (
    r"""(?<![\w-])(?:(?:ACCEPT|REJECT|SEND|HOLD)\s+[`*_]*[\w.-]+-[RF]\d+(?![\w-])[`*_]*(?:\s*\|\s*BASE\s+(?:yes|no))?"""
    r"""|BASE\s+(?:yes|no))[`*_"']*"""
)


def redact_reasons(text: str, reasons: list[str]) -> str:
    """Take the human's reasons out of text.  A distinctive one goes wherever it stands, also wrapped over lines; a short one,
    such as `no`, only right after a verdict that is quoted, because the same words occur in ordinary prose."""
    for why in reasons:
        words = why.rstrip(".! ").split()
        if not words:
            continue
        rx = r"(?:\s|[>#*](?=\s))+".join(map(re.escape, words))  # a quoted block may put > at the start of its lines
        text = re.sub(
            rf"(?P<verdict>{VERDICT_QUOTE})\s*:(?P<close>[`*_]*)\s*(?P<q>[\"'`*_]*){rx}(?P=q)(?!\w)",
            r"\g<verdict>\g<close>",
            text,
        )
        if len(words) >= DISTINCTIVE_WORDS:
            text = re.sub(r"\s*:\s*" + rx, "", text)
            text = re.sub(rx, REASON_PLACEHOLDER, text)
    return text


def verdict_only(f: Path, rx: re.Pattern[str]) -> str:
    """The public part of a verdict file: its verdict lines without the human's free-text reason (`ACCEPT <id> | BASE
    no`, `HOLD <id>`) and the decision's date; anything else (the human's other words, the orchestrator's notes) stays
    in the workspace."""
    lines = [line.strip() for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    return "".join(REASON.sub(r"\1", line) + "\n" for line in lines if rx.match(line)) + f"date: {decision_day(f, lines)}\n"


def reasons_of(f: Path) -> list[str]:
    """The human's free-text reasons in a verdict file (never published, also not where other files quote them)."""
    if not f.is_file():
        return []
    out = []
    for line in f.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^(?:ACCEPT|REJECT|SEND|HOLD)\s+\S+(?:\s*\|\s*BASE\s+(?:yes|no))?\s*:\s*(.+?)\s*$", line.strip())
        if m:
            out.append(m.group(1))
    return out


ATTRIBUTION = re.compile(
    r"^[^\n]*(?:🤖|Generated with \[?(?:Claude|Codex|Cursor|Gemini|Copilot|Aider)|Co-Authored-By:)[^\n]*\n?", re.M | re.I
)


def when(t: str | None) -> datetime.datetime | None:
    """An ISO time (with or without an offset, or a bare date) -> an aware datetime; None if absent or not a time.
    A bare date is UTC midnight, the same instant utc() and the launch-day logic use."""
    if not t:
        return None
    s = str(t).strip()
    try:
        d = datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if d.tzinfo:
        return d
    if len(s) <= 10:
        return d.replace(tzinfo=datetime.timezone.utc)
    return d.astimezone()


def utc(t: str | None) -> str | None:
    """An ISO time with an offset -> the same instant in UTC ("...Z"); a bare date or None is kept."""
    if not t or len(str(t)) <= 10:
        return t
    d = when(t)
    return d.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if d else t


SAFE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def safe_id(x: str) -> bool:
    return bool(SAFE_ID.fullmatch(x or "")) and ".." not in x


def slug(case_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(case_id)).strip("_") or "_"


def launch_agent(rec: dict[str, Any], tested_ids: set[str]) -> dict[str, Any]:
    agent, model = rec.get("agent"), rec.get("model")
    cmd = rec.get("cmd") or []
    if not agent and cmd:  # launch lines written before the agent/model fields existed
        agent = PROGRAM_TO_AGENT.get(Path(cmd[0]).name, Path(cmd[0]).name)
        if "--model" in cmd and cmd.index("--model") + 1 < len(cmd):
            model = cmd[cmd.index("--model") + 1]
        elif "-m" in cmd and cmd.index("-m") + 1 < len(cmd):
            model = cmd[cmd.index("-m") + 1]
    return {
        "cli": agent or "unknown",
        "model": model,
        "tested_template": rec.get("tested") if "tested" in rec else (agent in tested_ids),
    }


def resolved_model(logs: Path, role: str, nn: int | None) -> str | None:
    """The model the agent CLI actually used, from the first line of the role's transcript (an init line naming it)."""
    t = logs / f"{role}-{int(nn):02d}.jsonl" if nn is not None else None
    if not t or not t.is_file():
        return None
    try:
        with t.open(encoding="utf-8") as fh:
            first = json.loads(fh.readline() or "{}")
    except (OSError, ValueError):
        return None
    return first.get("model") if isinstance(first, dict) and isinstance(first.get("model"), str) else None


def read_launches(logs: Path, tested_ids: set[str]) -> list[dict[str, Any]]:
    """Launch lines, plus transcripts without one (running, or launcher stopped), sorted by start."""
    out, seen = [], set()
    f = logs / "launches.jsonl"
    for line in f.read_text(encoding="utf-8").splitlines() if f.is_file() else []:
        try:
            r = json.loads(line)
        except ValueError:
            continue
        role = r.get("role") or r.get("phase")
        seen.add((role, r.get("nn")))
        out.append(
            {
                "role": role,
                "nn": r.get("nn"),
                "case": r.get("case"),
                "fix": r.get("fix"),
                "round": r.get("round"),
                "start": r.get("start"),
                "end": r.get("end"),
                "seconds": r.get("seconds"),
                "exit": r.get("exit"),
                "agent": launch_agent(r, tested_ids),
                "recorded": True,
            }
        )
        out[-1]["agent"]["model"] = resolved_model(logs, role, r.get("nn")) or out[-1]["agent"]["model"]
    for t in sorted(logs.glob("*-[0-9][0-9].jsonl")) if logs.is_dir() else []:
        role, nn = t.stem.rsplit("-", 1)
        if (role, int(nn)) in seen:
            continue
        err = t.with_suffix(".err")
        out.append(
            {
                "role": role,
                "nn": int(nn),
                "case": None,
                "fix": None,
                "round": None,
                "start": iso_mtime(err) if err.exists() else None,
                "end": None,
                "seconds": None,
                "exit": None,
                "agent": None,
                "recorded": False,
                "last_write": iso_mtime(t),
                "has_txt": t.with_suffix(".txt").exists(),
            }
        )
    out.sort(
        key=lambda r: (
            when(r["start"]) is not None,
            when(r["start"]) or datetime.datetime.min.replace(tzinfo=datetime.timezone.utc),
        )
    )
    return out


def _home_re() -> re.Pattern[str] | None:
    paths = path_aliases(Path.home())
    if not paths:
        return None
    alts = "|".join(re.escape(p) for p in paths)
    return re.compile(f"(?:{alts})" + r"""(/[^\s"'`()<>|;,]*)?""")


WS_PATHS = path_aliases(WS, RAW_WS)
HOME_PATH = _home_re()
TMP_PATH = re.compile(r"""(?<![\w.~/])/(?:private/)?(?:var/)?tmp(/[^\s"'`()<>|;,}]*)?""")


def _last(m: re.Match[str], prefix: str = "") -> str:
    tail = (m.group(1) or "").rstrip("/").rsplit("/", 1)[-1]
    return (f"{prefix}{tail}" if prefix else f"<{tail}>") if tail else (prefix.rstrip("/") or "<home>")


def scrub_ws(text: str) -> str:
    """Replace every spelling of the workspace root (resolved or symlinked) with <workspace>."""
    for p in WS_PATHS:
        text = text.replace(p, "<workspace>")
    return text


def scrub(text: str) -> str:
    """Workspace paths become <workspace>; other paths under the home directory name the user and private folders so
    only the last part is kept, as <python>; a temporary path becomes <tmp>/<its last part>."""
    text = scrub_ws(text)
    if HOME_PATH:
        text = HOME_PATH.sub(_last, text)
    return TMP_PATH.sub(lambda m: _last(m, "<tmp>/") if m.group(1) else "<tmp>", text)


REMOVED: list[str] = []  # "<file>: <kind>" of each credential taken out of what is written, to tell the user


def publishable(text: str, where: str) -> str:
    """scrub(), and credentials replaced by <removed: kind>."""
    text, kinds = redact(scrub(text))
    REMOVED.extend(f"{where}: {k}" for k in kinds)
    return text


PRIVATE_RECORDS = ("history.md", "lessons.md", "launches.jsonl", "UPLIFT.md", "SCENE.md")  # stay in the workspace
ABOUT = """# About these files

These are the workspace records of one Physicist–Judge Loop run, as `pjl/export.py` exported them:
per case its case, the Judge's ruling, the explanation and its evidence; per fix the fix, its diff,
the Reviewer's answers and the evidence they cite. They are the agents' own records, not edited
after the run.

- Paths are workspace paths. `pjl/` is the framework's folder (frameworks/physicist-judge-loop/ in
  this repository); `pjl/run.py` and `pjl/video.py` are the scene commands the run's Uplift wrote,
  kept as frameworks/physicist-judge-loop/examples/robosuite-lift/ when the run was on that scene.
- Not published: raw runs (`runs/`, saved states such as `.npz` files), agent transcripts and the
  launch log, the workspace's history and lessons, the simulator clone (`sim/`), and files no
  published document cites. A mention of such a file may read "(not included)".
- Also not published: the videos from every camera (`evidence/angles/`), unless the explanation shows one.
  The command in `case.md` that writes them makes them again.
- `<workspace>` stands for the run's workspace folder, `<tmp>/...` for a temporary folder and
  `<name>` for a path on the run's machine: commands that use them need your own paths.
- `verdict.md` and `send_verdict.md` hold only the human's decision and its date.
"""
ENDED = ("sent", "rejected", "not_a_bug", "withdrawn", "stopped")  # a finding that needs nothing more from the run
TEXT = (
    ".md",
    ".json",
    ".jsonl",
    ".diff",
    ".patch",
    ".html",
    ".htm",
    ".txt",
    ".log",
    ".csv",
    ".tsv",
    ".py",
    ".svg",
    ".sh",
    ".yaml",
    ".yml",
    ".toml",
    ".cfg",
    ".ini",
    ".xml",
    ".urdf",
)
CITING = (".md", ".html", ".txt", ".py", ".sh")  # the files whose mentions of other files are followed
CORE = {
    "cases": (
        "case.md",
        "ruling.md",
        "review.md",
        "verdict.md",
        "explanation.html",
        "demo.diff",
        "base.diff",
        "evidence/key.mp4",
        "WITHDRAWN.md",
        "BLOCKED.md",
    ),
    "fixes": (
        "fix.md",
        "fix.diff",
        "send.diff",
        "current.diff",
        "fix_review.md",
        "send_verdict.md",
        "evidence/key.mp4",
        "BLOCKED.md",
    ),
}


ANGLE_VIDEO = re.compile(r"(cases|fixes)/[^/]+/evidence/angles/.+\.mp4")
# a mention of the folder or of a video in it (in case.md also as angles/x.mp4)
ANGLE_MENTION = re.compile(
    r"(?<![\w.-])(?:[\w$.-]+/)*(?:evidence/angles(?P<file>/[\w*-]+\.mp4)?/?|angles(?P<listed>/[\w*-]+\.mp4))"
    r"(?![\w.-]*[\w-])"
)


def angle_videos(sources: dict[str, Path]) -> set[str]:
    """The camera-angle videos to leave out, of sources ({results path: file}): they are for the human's card, and more than
    half of a run's size.  Not those that the folder's explanation.html shows or links to."""
    out = set()
    for rel in filter(ANGLE_VIDEO.fullmatch, sources):
        kind, name, inner = rel.split("/", 2)
        page = sources.get(f"{kind}/{name}/explanation.html")
        text = page.read_text(encoding="utf-8", errors="replace") if page else ""
        if not re.search(r"""\b(?:src|href|poster)\s*=\s*["']?(?:\./)?""" + re.escape(inner) + r"(?![\w.-])", text, re.I):
            out.add(rel)
    return out


def mark_angle_videos(text: str, kept: set[str]) -> str:
    """Say "(not included)" where a text cites the camera-angle videos.  Not after --angles: there the path is where the
    command writes them.  kept: the names of those that are included."""

    def mark(m: re.Match[str]) -> str:
        written = re.search(r"""--angles(?:[\s=]|\\\n)+["']?$""", text[: m.start()])
        after = text[m.end() :]
        if after.startswith((" (not included)", "/", "*", "{", "<", "$")):  # said already, or another file of the folder
            return m[0]
        name = (m["file"] or m["listed"] or "").strip("/")
        included = name in kept if name and "*" not in name else bool(kept)
        return m[0] if written or included else m[0] + " (not included)"

    return ANGLE_MENTION.sub(mark, text)


class CitedFolder:
    """The files of one case or fix folder, indexed once, to find which of them a text cites."""

    TAIL = r"""(?=$|[\s`'")\],;:]|\.(?:\s|$))"""

    def __init__(self, kind: str, name: str, inners: list[str], skip: set[str]) -> None:
        self.kind, self.name = kind, name
        bases = collections.Counter(i.rsplit("/", 1)[-1] for i in inners)
        self.unique = {b for b, n in bases.items() if n == 1}
        dirs = {i.rsplit("/", 1)[0] for i in inners if "/" in i}
        self.dirs = dirs | {d.rsplit("/", k)[0] for d in dirs for k in range(1, d.count("/") + 1)}
        self.holders = {i: [d for d in self.dirs if i.startswith(d + "/")] for i in inners}
        # not yet cited by name, in a fixed order; a file kept through a folder stays here, since a later file may name it
        self.pending = [i for i in sorted(inners) if f"{kind}/{name}/{i}" not in skip]
        self.compiled: dict[tuple[str, str], re.Pattern[str]] = {}

    def found(self, what: str, path: str, text: str) -> bool:
        """Is path in text, as what: a "path", a "folder", a "top folder" (cited with its /) or a bare file "name"?"""
        if path not in text:  # much faster than the expression
            return False
        rx = self.compiled.get((what, path))
        if rx is None:
            before, after = r"(?<![\w.-])" + ("" if what == "name" else r"(?:[\w$.-]+/)*"), r"(?![\w-])"
            if what in ("folder", "top folder"):
                after = ("/?" if what == "folder" else "/") + self.TAIL
            rx = self.compiled[what, path] = re.compile(before + re.escape(path) + after, re.M)
        return bool(rx.search(text))

    def cited(self, rel: str, text: str, globs: list[str]) -> list[tuple[str, bool]]:
        """-> (file, whether by name rather than through its folder or a glob) of every pending file that rel's text cites."""
        here = rel.startswith(f"{self.kind}/{self.name}/")
        pre = "" if here else self.name + "/"
        folders = {d for d in self.dirs if self.found("folder" if "/" in d else "top folder", pre + d, text)}
        patterns = [
            re.sub(r"^.*?(?=evidence/|scripts/)", "", g.split(self.name + "/", 1)[-1])
            for g in globs
            if "/" in g and (here or self.name + "/" in g)
        ]
        out, left = [], []
        for inner in self.pending:
            full, base = f"{self.kind}/{self.name}/{inner}", inner.rsplit("/", 1)[-1]
            by_name = full != rel and (  # a file that names itself is not cited by that
                self.found("path", pre + inner, text) or (here and base in self.unique and self.found("name", base, text))
            )
            if by_name:
                out.append((full, True))
                continue
            left.append(inner)
            if not folders.isdisjoint(self.holders[inner]) or any(fnmatch.fnmatch(inner, p) for p in patterns):
                out.append((full, False))
        self.pending = left
        return out


def select_cited(sources: dict[str, Path], left_out: Callable[[str], bool]) -> list[str]:
    """The files of the case and fix folders to publish: the core files, then every file they cite, and what those cite,
    until nothing new is cited.  A citation is a file's path inside its case or fix folder (`evidence/x.json`, also with
    a prefix such as `$CASE/` or `pjl/fixes/<id>/`), its file name when no other file there has it, a folder that holds it
    (`evidence/hold_traces/`) or a glob that matches it (`evidence/probes/s*_*.json`).  A file reached only through a
    folder or a glob is dropped when it is a byte-identical copy of a kept file.  sources: {results path: file}."""
    omitted = {rel for rel in sources if left_out(rel)}
    keep = {rel for rel in sources if rel not in omitted and rel.split("/", 2)[2] in CORE.get(rel.split("/", 1)[0], ())}
    explicit, todo = set(keep), sorted(keep)
    by_dir: dict[tuple[str, str], list[str]] = {}
    for rel in sources:
        kind, name, inner = rel.split("/", 2)
        by_dir.setdefault((kind, name), []).append(inner)
    folders = [CitedFolder(kind, name, inners, keep | omitted) for (kind, name), inners in by_dir.items()]
    while todo:
        rel = todo.pop()
        if not rel.endswith(CITING):
            continue
        text = sources[rel].read_text(encoding="utf-8", errors="replace")
        globs = re.findall(r"[\w$./-]*\*[\w*./-]*", text)
        for folder in folders:
            for full, by_name in folder.cited(rel, text, globs):
                if by_name:
                    explicit.add(full)
                if full not in keep:
                    keep.add(full)
                    todo.append(full)
    digest: dict[str, str] = {}
    for rel in sorted(explicit):
        digest.setdefault(hashlib.sha256(sources[rel].read_bytes()).hexdigest(), rel)
    out = []
    for rel in sorted(keep):
        h = hashlib.sha256(sources[rel].read_bytes()).hexdigest()
        if rel not in explicit and h in digest:
            continue  # a copy of a kept file, reached only through its folder or a glob
        digest.setdefault(h, rel)
        out.append(rel)
    return out


def chosen_level(fix_md: dict[str, str]) -> str | None:
    """fix.md ## level: the level whose line says it was chosen (`- **simulator core** | **Chosen ...`), else the first
    line, shortened."""
    sec = fix_md.get("level", "")
    m = re.search(r"^-\s*\*\*([^*|]+?)\*\*\s*\|\s*\**\s*chosen", sec, re.M | re.I)
    if m:
        return m.group(1).strip()
    line = first_line(fix_md, "level")
    return (line[:157] + "...") if line and len(line) > 160 else line


COST_LINE = re.compile(r"\b(?:pass|fail|undecided): run time ([+-]?\d+(?:\.\d+)?) % \(\d+ % interval")  # what cost.py prints


def measured_cost(fd: Path) -> float | None:
    """The fix's run-time cost in %, from the line cost.py printed: evidence/cost.md (cost.py's own file), else `## cost`
    of fix.md.  None without such a line, or when a text holds several with different values: it is not guessed."""
    md = fd / "evidence" / "cost.md"
    for text in (
        md.read_text(encoding="utf-8", errors="replace") if md.is_file() else "",
        sections(fd / "fix.md").get("cost", ""),
    ):
        found = {float(x) + 0.0 for x in COST_LINE.findall(text)}  # + 0.0: "-0.0" is 0.0
        if found:
            return found.pop() if len(found) == 1 else None
    return None


def given_costs(items: list[str]) -> dict[str, float]:
    """--cost FIX_ID=PCT ... -> {fix id: percent}."""
    out = {}
    for x in items:
        fid, _, v = x.partition("=")
        try:
            out[fid] = float(v.strip().rstrip("%"))
        except ValueError:
            out[fid] = math.nan
        if not math.isfinite(out[fid]):
            sys.exit(f"export.py: --cost {x}: expected FIX_ID=PCT, a number in percent (for example s-F01=0.3)")
    return out


def parse_verdict(f: Path) -> dict[str, Any] | None:
    if not f.is_file():
        return None
    lines = [line.strip() for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    vt = lines[0] if lines else ""
    date, at = decision_day(f, lines), iso_mtime(f)
    if vt == "STOP":
        return {"decision": "stop", "base": None, "reason": None, "date": date, "at": at}
    mv = re.match(r"(ACCEPT|REJECT)\s+\S+\s*(?:\|\s*BASE\s+(yes|no)(?::\s*(.*))?|:\s*(.*))?$", vt)
    return (
        {"decision": mv.group(1).lower(), "base": mv.group(2), "reason": mv.group(3) or mv.group(4), "date": date, "at": at}
        if mv
        else None
    )


def returned_before(review: dict[str, str]) -> bool:
    """fix_review.md: does its `## outcome` say that the fix was returned once?"""
    return "yes" in review.get("outcome", "").lower().split("returned before:")[-1][:6]


def parse_send(f: Path) -> dict[str, Any] | None:
    """send_verdict.md: the last line counts (a HOLD may later be followed by a SEND)."""
    if not f.is_file():
        return None
    lines = [line.strip() for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]
    dec = [line for line in lines if SEND_LINE.match(line)]
    m = re.match(r"(SEND|HOLD)\s+\S+\s*(?::\s*(.*))?$", dec[-1]) if dec else None
    return (
        {"decision": m.group(1).lower(), "reason": m.group(2), "date": decision_day(f, lines), "at": iso_mtime(f)} if m else None
    )


def main(argv: list[str] | None = None) -> int:  # noqa: C901
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--repo", type=Path, required=True, help="your SolveSim2Real checkout")
    ap.add_argument("--benchmark", required=True)
    ap.add_argument("--case", required=True, help="the case id exactly as in registry/benchmarks/<benchmark>.json")
    ap.add_argument("--run-id", help="default: <date of the first launch>-r1")
    ap.add_argument("--contributor", help="your GitHub user name (credit; the author of the upstream PR)")
    ap.add_argument("--verifier", help="optional: GitHub user name of the human who gave the verdicts, if they want to be named")
    ap.add_argument("--orchestrator", help="CLI:MODEL or human (default: pjl/agent_choice.json)")
    ap.add_argument("--pr", action="append", default=[], metavar="FIX_ID=URL", help="the upstream PR of a fix the human sent")
    ap.add_argument(
        "--cost",
        action="append",
        default=[],
        metavar="FIX_ID=PCT",
        help="the measured run-time cost of a fix in %% (default: the line cost.py printed)",
    )
    ap.add_argument(
        "--omit",
        action="append",
        default=[],
        metavar="PATH",
        help="leave this cited file or folder (a path in the results folder, e.g. fixes/X-F01/evidence/old) out",
    )
    ap.add_argument(
        "--replace", action="store_true", help="replace a run with the same id recorded under another contributor (only your own)"
    )
    ap.add_argument(
        "--force", action="store_true", help="export although --benchmark/--case differ from the workspace's SIMULATION.json"
    )
    ap.add_argument(
        "--ended",
        action="store_true",
        help="the run was stopped for good: record it as finished, so that its case is open to others",
    )
    ap.add_argument("--record-only", action="store_true", help="write only the progress record, copy no results")
    ap.add_argument("--record-out", type=Path, help="write the record to this file instead of the registry")
    ap.add_argument("--note", help="a note on the run")
    ap.add_argument("--workspace", type=Path, help="the workspace root (default: the folder that holds this pjl/)")
    a = ap.parse_args(argv)
    global HERE, WS, WS_PATHS, HOME_PATH  # noqa: PLW0603  # one workspace per process, set here
    if a.workspace:
        WS = a.workspace.resolve()
        HERE = WS / "pjl"
        WS_PATHS = path_aliases(WS, a.workspace)
    else:
        HERE = FW
        WS = HERE.parent
        WS_PATHS = path_aliases(WS, RAW_WS)
    HOME_PATH = _home_re()
    repo = a.repo.resolve()
    sim_ptr = WS / "SIMULATION.json"  # what tools/init_workspace.py pointed this workspace at
    if sim_ptr.is_file() and not a.force:
        ptr = json.loads(sim_ptr.read_text(encoding="utf-8"))
        want = ((ptr.get("benchmark") or {}).get("id"), str((ptr.get("case") or {}).get("id")))
        if want != (a.benchmark, str(a.case)):
            sys.exit(
                f"export.py: this workspace was made for benchmark {want[0]!r}, case {want[1]!r} (SIMULATION.json), "
                f"not {a.benchmark!r}, {a.case!r}; check the flags (or --force)"
            )
    man = json.loads((FW / "framework.json").read_text(encoding="utf-8"))
    tested_ids = set()
    kj = repo / "agents" / "agents.json"
    if kj.is_file():
        tested_ids = {x["id"] for x in json.loads(kj.read_text(encoding="utf-8"))["agents"] if x.get("tested")}
    state = json.loads((WS / ".solvesim2real.json").read_text()) if (WS / ".solvesim2real.json").is_file() else {}
    choice = json.loads((HERE / "agent_choice.json").read_text()) if (HERE / "agent_choice.json").is_file() else {}
    slots_choice = choice.get("slots") or {}
    launches = read_launches(HERE / "logs", tested_ids)
    prs = dict(x.split("=", 1) for x in a.pr)
    costs = given_costs(a.cost)

    # ---- simulator
    v = json.loads((WS / "sim" / "version.json").read_text()) if (WS / "sim" / "version.json").is_file() else None
    up = sections(WS / "UPLIFT.md")
    m = re.match(r"(\S+) (\S+) commit", first_line(up, "to") or "")
    py = re.search(r"Python (\d+\.\d+(?:\.\d+)?)", up.get("to", ""))
    simulator = None
    reg_b = {}
    bf = repo / "registry" / "benchmarks" / f"{a.benchmark}.json"
    if bf.is_file():
        reg_b = json.loads(bf.read_text(encoding="utf-8"))
    if v:
        simulator = {
            "name": m.group(1) if m else (v.get("simulator") or v.get("package")),
            "version": m.group(2) if m else None,
            "repo": v["repo"],
            "branch": v.get("branch"),
            "commit": v["commit"],
            "commit_date": v.get("commit_date"),
            "engine": v.get("engine") or reg_b.get("engine"),
            "engine_version": v.get("engine_version"),
            "python": py.group(1) if py else None,
        }

    # ---- candidates (every round's file)
    candidates, tops = [], {}
    for cf in sorted(HERE.glob("candidates*.md")):
        text = cf.read_text(encoding="utf-8")
        mr = re.search(r"round[- ](\d+)", text[:200], re.I)
        rnd = int(mr.group(1)) if mr else None
        top = re.search(r"^Top:\s*(C\d+|none)", text, re.M)
        tops[rnd] = top.group(1) if top else None
        for blk in re.split(r"^## ", text, flags=re.M)[1:]:
            head, _, body = blk.partition("\n")
            mc = re.match(r"(C\d+)\s+(.*)", head.strip())
            if not mc:
                continue
            rank = re.search(r"^- rank:\s*(\d+)", body, re.M)
            kind = re.search(r"^- kind:\s*(.+)$", body, re.M)
            parts = [re.sub(r"\s+", " ", x.split(" | ")[0]).strip()[:160] for x in re.findall(r"^  - (P\d+ .*)$", body, re.M)]
            candidates.append(
                {
                    "id": mc.group(1),
                    "round": rnd,
                    "title": mc.group(2).strip(),
                    "rank": int(rank.group(1)) if rank else None,
                    "kind": kind.group(1).strip() if kind else None,
                    "parts": parts,
                    "top": bool(top and top.group(1) == mc.group(1)),
                }
            )

    # ---- cases (framework detail) and fixes
    d_fixes: dict[str, dict[str, Any]]
    info: dict[str, dict[str, Any]]
    d_cases, d_fixes, info = [], {}, {}
    for cd in sorted((HERE / "cases").glob("*-R[0-9][0-9]")):
        cid, rnd = cd.name, int(cd.name.rsplit("-R", 1)[1])
        c, r = sections(cd / "case.md"), sections(cd / "ruling.md")
        answers = {
            mm.group(1).upper(): mm.group(2).lower()
            for mm in re.finditer(r"^\s*\|\s*(Q[1-8])\s*\|\s*(yes|no|unclear)\s*\|", r.get("answers", ""), re.M | re.I)
        }
        ruling = first_line(r, "overall")
        ruling = ruling if ruling in ("bug", "not a bug") else None
        verdict = parse_verdict(cd / "verdict.md")
        cand = tops.get(rnd) if rnd in tops else tops.get(None)
        title = first_line(c, "title") or next(
            (k["title"] for k in candidates if k["id"] == cand and k["round"] in (rnd, None)), None
        )
        claim = (
            first_line(c, "claim")
            or ((cd / "WITHDRAWN.md").read_text().splitlines()[0] if (cd / "WITHDRAWN.md").is_file() else None)
            or "(no claim written yet)"
        )
        info[cid] = {
            "dir": cd,
            "round": rnd,
            "ruling": ruling,
            "verdict": verdict,
            "review": (cd / "review.md").is_file(),
            "claim": claim,
            "title": title,
            "minor": answers.get("Q8") != "yes",
            "complete": bool(c.get("claim")),
            "withdrawn": (cd / "WITHDRAWN.md").is_file(),
            "blocked": (cd / "BLOCKED.md").is_file(),
        }
        d_cases.append(
            {
                "id": cid,
                "round": rnd,
                "candidate": cand,
                "kind": first_line(c, "kind"),
                "bug_location": first_line(c, "bug_location"),
                "ruling": ruling,
                "judge_answers": " ".join(f"{q} {x}" for q, x in answers.items()) or None,
                "returned_once": info[cid]["review"],
                "human_verdict": (verdict["decision"] + (f", base {verdict['base']}" if verdict["base"] else ""))
                if verdict
                else None,
            }
        )
    for fd in sorted((HERE / "fixes").glob("*-F[0-9][0-9]")):
        fid = fd.name
        cid = fid.rsplit("-F", 1)[0] + "-R" + fid.rsplit("-F", 1)[1]
        fr = sections(fd / "fix_review.md")
        outcome = first_line(fr, "outcome")
        outcome = outcome if outcome in ("approve", "return", "reject") else None
        ans = {
            mm.group(1).upper(): mm.group(2).lower()
            for mm in re.finditer(r"^\s*\|\s*(F[1-5])\s*\|\s*(yes|no)\s*\|", fr.get("answers", ""), re.M | re.I)
        }
        corr = [line for line in launches if line["role"] == "corrector" and line["case"] in (cid, None)]
        running = bool(corr) and not corr[-1]["recorded"]
        if (fd / "BLOCKED.md").is_file():
            st = "blocked"
        elif outcome == "approve":
            st = "approved"
        elif outcome == "reject":
            st = "rejected"
        elif running or not (fd / "fix.md").is_file():
            st = "in_progress"
        else:
            st = "in_review"
        send = parse_send(fd / "send_verdict.md")
        held = sorted((fd / "held").glob("[0-9][0-9]"))
        if send and st != "approved":
            sys.exit(f"export.py: {fid} has send_verdict.md but is not approved by the Reviewer")
        d_fixes[cid] = {
            "id": fid,
            "case": cid,
            "status": st,
            "level": chosen_level(sections(fd / "fix.md")) if st != "in_progress" else None,
            "reviewer": outcome,
            "reviewer_answers": " ".join(f"{q} {x}" for q, x in ans.items()) or None,
            "returned_once": returned_before(fr),
            "send_verdict": send["decision"] if send else None,
            "_held": [s for s in (parse_send(h / "send_verdict.md") for h in held) if s],
            "_held_reviews": [
                o
                for s in (sections(h / "fix_review.md") for h in held)
                for o in (["return"] if returned_before(s) else []) + ["approve"]
            ],
            "_send": send,
            "_dir": fd,
            "_cost": costs[fid] if fid in costs else measured_cost(fd),
        }
        if st == "approved" and d_fixes[cid]["_cost"] is None:
            print(
                f"export.py: warning: no run-time cost found for {fid} (no single cost.py line in evidence/cost.md or "
                f"## cost of fix.md); give the measured one with --cost {fid}=PCT",
                file=sys.stderr,
            )
    unknown = sorted(set(costs) - {f["id"] for f in d_fixes.values()})
    if unknown:
        sys.exit(f"export.py: --cost: no fix {', '.join(unknown)} in pjl/fixes/")
    for fid in prs:
        x = next((f for f in d_fixes.values() if f["id"] == fid), None)
        if not x or not x["_send"] or x["_send"]["decision"] != "send":
            sys.exit(
                f"export.py: --pr {fid}: the human has not replied SEND {fid} (fixes/{fid}/send_verdict.md); "
                "no upstream PR may be recorded before that (framework contract)"
            )

    # ---- phases, in launch order; the human decisions placed at their time
    def finding_of(line: dict[str, Any]) -> str | None:
        case: str | None = line["case"]
        fix: str | None = line["fix"]
        if case:
            return case
        if fix and "-F" in fix:
            return fix.rsplit("-F", 1)[0] + "-R" + fix.rsplit("-F", 1)[1]
        return None

    judge_seen: dict[str | None, int]
    phases, judge_seen, scout_round = [], {}, 0
    for i, line in enumerate(launches):
        role, note, outcome = line["role"], None, None
        fnd = finding_of(line)
        if not line["recorded"]:
            newest = all(not x["recorded"] for x in launches[i:])
            status = "running" if newest and not line.get("has_txt") and not a.ended else "failed"
            note = (
                "in progress when exported"
                if status == "running"
                else "no launch line (its launcher was stopped): duration unknown"
            )
            prev = [x for x in launches[:i] if x["recorded"] and finding_of(x)]
            fnd = finding_of(prev[-1]) if prev else None
            ch = slots_choice.get(role) or {}
            last = [x for x in launches[:i] if x["recorded"]]
            line["agent"] = {
                "cli": ch.get("cli") or (last[-1]["agent"]["cli"] if last else "unknown"),
                "model": resolved_model(HERE / "logs", role, line["nn"])
                or ch.get("model")
                or (last[-1]["agent"]["model"] if last else None),
                "tested_template": last[-1]["agent"].get("tested_template") if last else None,
            }
        else:
            status = "done" if line["exit"] == 0 else "failed"
        inf = info.get(fnd or "", {})
        if role == "scout":
            # the round launch.py recorded; a launch without one (an older log, or no launch line) counts as a new round
            rnd = line["round"] or scout_round + 1
            scout_round = max(scout_round, rnd)
        else:
            rnd = inf.get("round")
        if role == "uplift":
            outcome = first_line(up, "outcome") if line is [x for x in launches if x["role"] == "uplift"][-1] else None
        elif role == "scout":
            key = rnd if rnd in tops else None  # a candidates.md whose heading names no round counts for any round
            outcome = ("candidates" if any(c["round"] == key for c in candidates) else "none") if key in tops else None
        elif role == "investigator":
            earlier = [x for x in launches[:i] if x["role"] == "investigator" and finding_of(x) == fnd]
            outcome = "answered_review" if earlier and inf.get("review") else ("withdrawn" if inf.get("withdrawn") else "case")
        elif role == "judge":
            k = judge_seen.get(fnd, 0)
            judge_seen[fnd] = k + 1
            seq = (
                (["returned"] if inf.get("review") else [])
                + ([inf["ruling"]] if inf.get("ruling") else [])
                + (["lesson"] if inf.get("verdict") and inf["verdict"]["decision"] != "stop" else [])
            )
            outcome = seq[k] if k < len(seq) else None
        elif role == "corrector":
            outcome = "fix" if status == "done" else None
        elif role == "reviewer":
            fx_ = d_fixes.get(fnd or "") or {}
            k = sum(x["role"] == "reviewer" and finding_of(x) == fnd for x in launches[:i])
            later = [x for x in launches[i + 1 :] if x["role"] == "reviewer" and finding_of(x) == fnd]
            earlier_reviews = fx_.get("_held_reviews") or []  # the reviews before a HOLD, one or two launches each
            if k < len(earlier_reviews):
                outcome = earlier_reviews[k]
            else:
                outcome = "return" if later and fx_.get("returned_once") else fx_.get("reviewer")
        if status == "failed" and outcome and not line["recorded"]:
            status = "done"
            note = f"{note}; its result files were written before it was stopped"
        dur = line["seconds"]  # None without a launch line: its start is not known, only when its files were last written
        end = line["end"] or (line.get("last_write") if status != "running" else None)
        phases.append(
            {
                "phase": role,
                "round": rnd,
                "finding": fnd,
                "status": status,
                "started": line["start"],
                "ended": end,
                "duration_s": dur,
                "agent": line["agent"],
                "outcome": outcome,
                "launches": [
                    {
                        "nn": line["nn"],
                        "agent": line["agent"],
                        "start": line["start"],
                        "end": end,
                        "duration_s": dur,
                        "exit": line["exit"],
                        "note": note,
                    }
                ],
                "note": note,
            }
        )
    human = {"cli": "human", "model": None, "tested_template": None}

    # at: the instant that orders it (a decision file's time); the record keeps the day
    def place(ph: dict[str, Any], at: str | None = None) -> None:
        t = when(at or ph["started"])
        ph["_at"] = at or ph["started"]

        def at_of(p: dict[str, Any]) -> datetime.datetime | None:
            return when(p.get("_at") or p.get("started"))  # None: a phase still waiting has no time

        i = next((i for i, p in enumerate(phases) if t and (u := at_of(p)) and u > t), len(phases))
        phases.insert(i, ph)

    for cid, inf in info.items():
        if inf["verdict"]:
            place(
                {
                    "phase": "human_verdict",
                    "round": inf["round"],
                    "finding": cid,
                    "status": "done",
                    "started": inf["verdict"]["date"],
                    "ended": inf["verdict"]["date"],
                    "duration_s": None,
                    "agent": human,
                    "outcome": inf["verdict"]["decision"],
                    "launches": [],
                    "note": None,
                },
                inf["verdict"]["at"],
            )
        elif inf["ruling"] == "bug" and not inf["minor"]:  # a minor finding is not shown to the human
            phases.append(
                {
                    "phase": "human_verdict",
                    "round": inf["round"],
                    "finding": cid,
                    "status": "waiting",
                    "agent": human,
                    "outcome": None,
                    "launches": [],
                }
            )
        fx = d_fixes.get(cid)
        for s in (fx["_held"] + ([fx["_send"]] if fx["_send"] else [])) if fx else []:
            place(
                {
                    "phase": "send_verdict",
                    "round": inf["round"],
                    "finding": cid,
                    "status": "done",
                    "started": s["date"],
                    "ended": s["date"],
                    "duration_s": None,
                    "agent": human,
                    "outcome": s["decision"],
                    "launches": [],
                    "note": None,
                },
                s["at"],
            )
        if fx and not fx["_send"] and fx["status"] == "approved":
            phases.append(
                {
                    "phase": "send_verdict",
                    "round": inf["round"],
                    "finding": cid,
                    "status": "waiting",
                    "agent": human,
                    "outcome": None,
                    "launches": [],
                }
            )

    # ---- the agent signature: who filled each slot
    agents = {}
    for s in man["agent_signature"]:
        used = [p for p in phases if p["phase"] == s.get("phase") and p.get("agent")]
        if s["launched_by"] == "user":
            o = a.orchestrator or (
                f"{slots_choice[s['id']]['cli']}:{slots_choice[s['id']].get('model') or ''}" if s["id"] in slots_choice else None
            )
            if not o:
                sys.exit(
                    f"export.py: who was the {s['id']}? pass --orchestrator CLI:MODEL (or human), "
                    "or record it with pjl/choose_agents.py"
                )
            cli, _, model = o.partition(":")
            model = re.sub(r"[^a-z0-9.-]+", "-", model.strip().lower()).replace(".", "-").strip("-") if " " in model else model
            agents[s["id"]] = {"status": "recorded", "cli": cli, "model": model or None, "tested_template": None, "note": None}
        elif used:
            ag = used[-1]["agent"]
            models = sorted({(p["agent"]["cli"], p["agent"]["model"] or "") for p in used})
            agents[s["id"]] = {
                "status": "recorded",
                "cli": ag["cli"],
                "model": ag["model"],
                "tested_template": ag.get("tested_template"),
                "note": None if len(models) == 1 else "several: " + ", ".join(f"{c}/{m}" for c, m in models),
            }
        else:
            agents[s["id"]] = {"status": "not_run_yet", "cli": None, "model": None, "tested_template": None, "note": None}
    if (HERE / "improvement.md").is_file():
        t = iso_mtime(HERE / "improvement.md")
        o = agents.get("orchestrator") or {}
        place(
            {
                "phase": "improve",
                "round": None,
                "finding": None,
                "status": "done",
                "started": t,
                "ended": t,
                "duration_s": None,
                "agent": {"cli": o.get("cli") or "human", "model": o.get("model"), "tested_template": None},
                "outcome": "proposal",
                "launches": [],
                "note": None,
            }
        )

    for ph in phases:
        ph.pop("_at", None)
    starts = [p["started"] for p in phases if p.get("started") and len(p["started"]) > 10] or [
        p["started"] for p in phases if p.get("started")
    ]  # a launch's time before a decision's bare day
    day = (min(starts) if starts else datetime.date.today().isoformat())[:10]  # noqa: DTZ011  # the user's day
    run_id = a.run_id or f"{day}-{a.contributor or 'anonymous'}-r1"
    for what, given in (("--benchmark", a.benchmark), ("--case (as a folder name)", slug(a.case)), ("--run-id", run_id)):
        if not safe_id(given):
            sys.exit(f"export.py: {what} {given!r}: only letters, digits, '.', '_' and '-' (and no '..')")
    if len(run_id) > 64:
        sys.exit(f"export.py: --run-id {run_id!r} is longer than 64 characters")
    rd: str | None = f"contributions/{a.benchmark}/{slug(a.case)}/{run_id}"
    dest = repo / rd
    if not dest.resolve().is_relative_to((repo / "contributions").resolve()):
        sys.exit(f"export.py: {rd} is outside contributions/")

    rec_path = a.record_out or repo / "registry" / "progress" / a.benchmark / f"{slug(a.case)}.json"
    old = json.loads(rec_path.read_text()) if rec_path.is_file() else None
    same = next((r for r in (old or {}).get("runs", []) if r.get("id") == run_id), None)
    if same and same.get("contributor") != a.contributor and not a.replace:
        sys.exit(
            f"export.py: run {run_id} of this case is @{same.get('contributor')}'s; choose another --run-id "
            f"(or --replace, only for your own run recorded under another name)"
        )

    # ---- results folder
    if not a.record_only:
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        omitted = []

        reasons = sorted(
            {w for i in info.values() for w in reasons_of(i["dir"] / "verdict.md")}
            | {w for f in d_fixes.values() for v in f["_dir"].rglob("send_verdict.md") for w in reasons_of(v)},
            key=len,
            reverse=True,
        )
        sources = {}  # path in the results folder -> workspace file, for every file of the case and fix folders
        for folder, dirs in (("cases", [i["dir"] for i in info.values()]), ("fixes", [f["_dir"] for f in d_fixes.values()])):
            for src in dirs:
                for p in sorted(src.rglob("*")):
                    relp = p.relative_to(src)
                    if (
                        p.is_file()
                        and not (set(relp.parts[:-1]) & SKIP_DIRS)
                        and p.name not in SKIP_FILES
                        and not p.name.endswith(SKIP_SUFFIX)
                    ):
                        sources[f"{folder}/{src.name}/{relp.as_posix()}"] = p
        omit = [o.strip("/") for o in a.omit]

        def left_out(rel: str) -> bool:
            return rel in angles or any(rel == o or rel.startswith(o + "/") for o in omit)

        angles = angle_videos(sources)
        keep = select_cited(sources, left_out)
        for rel in keep:
            src = sources[rel]
            if src.stat().st_size > MAX_FILE:
                omitted.append(f"{rel} ({src.stat().st_size / 1e6:.1f} MB)")
                continue
            out = dest / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            if src.name == "verdict.md":
                out.write_text(verdict_only(src, VERDICT_LINE), encoding="utf-8")
            elif src.name == "send_verdict.md":
                out.write_text(verdict_only(src, SEND_LINE), encoding="utf-8")
            elif src.suffix in TEXT:
                t = scrub_ws(src.read_text(encoding="utf-8", errors="replace"))
                t = ATTRIBUTION.sub("", t)  # "Generated with <agent tool>" lines: not part of the results
                t = redact_reasons(t, reasons)  # a quoted verdict keeps its decision, not the human's words
                # a kept file's mention of a left-out path, or of a workspace record that is never copied, says so
                for o in omit + list(PRIVATE_RECORDS) + [c.name for c in HERE.glob("candidates*.md")]:
                    o_rel = o.split("/", 2)[2] if o.count("/") >= 2 else o
                    t = re.sub(r"(?<![\w.-])((?:[\w$.-]+/)*" + re.escape(o_rel) + r"/?)(?![\w.-]*[\w-])", r"\1 (not included)", t)
                if angles and src.suffix in (".md", ".html"):
                    t = mark_angle_videos(t, {Path(x).name for x in keep if ANGLE_VIDEO.fullmatch(x)})
                t = publishable(t, rel)
                if src.suffix in (".sh", ".py"):  # a default path that only existed on the run's machine: required now
                    t = re.sub(r"\$\{(\w+):-<tmp>/([^}]*)\}", r"${\1:?set \1 to your folder like \2}", t)
                out.write_text(t, encoding="utf-8")
            else:
                shutil.copy2(src, out)
        if keep:
            notes = HERE / "export_notes.md"  # the orchestrator's notes for readers (known issues), if any
            (dest / "README.md").write_text(
                ABOUT
                + (
                    "\n## Notes on this run\n\n"
                    + publishable(notes.read_text(encoding="utf-8"), "export_notes.md").strip()
                    + "\n"
                    if notes.is_file()
                    else ""
                ),
                encoding="utf-8",
            )
        if omitted:
            (dest / "LINKS.md").write_text(
                "# Files not in this folder\nEach was over the size limit; host it elsewhere "
                "(a release asset, Zenodo, a dataset hub) and put its URL after the arrow.\n"
                + "".join(f"- {o} -> <URL>\n" for o in omitted),
                encoding="utf-8",
            )
        if not any(p.is_file() for p in dest.rglob("*")):  # nothing to publish yet (only candidates): no folder
            shutil.rmtree(dest)
            rd = None
            for up in (dest.parent, dest.parent.parent):  # and the case and benchmark folders it would have made
                if up.is_dir() and not any(up.iterdir()):
                    up.rmdir()
        print(
            f"results: {dest if rd else 'none (nothing to publish yet)'} "
            f"({sum(p.stat().st_size for p in dest.rglob('*') if p.is_file()) / 1e6 if rd else 0:.1f} MB"
            f"{'; omitted ' + str(len(omitted)) + ' files, listed in LINKS.md' if omitted else ''})"
        )
    have: Callable[[str], str | None] = (
        (lambda rel: f"{rd}/{rel}" if (dest / rel).is_file() else None) if not a.record_only else (lambda _: None)
    )

    # ---- findings (the contract)
    findings = []
    for cid, inf in info.items():
        fx, vd = d_fixes.get(cid), inf["verdict"]
        send = fx["_send"] if fx else None
        if inf["withdrawn"]:
            st = "withdrawn"
        elif vd and vd["decision"] == "reject":
            st = "rejected"
        elif vd and vd["decision"] == "stop":
            st = "stopped"
        elif vd:
            st = "verified"
            if fx:
                st = {"approved": "awaiting_send", "rejected": "correction_rejected"}.get(fx["status"], "correcting")
                if send:
                    st = "ready_to_send" if send["decision"] == "send" else "held"
                if fx["id"] in prs:
                    st = "sent"
        elif inf["ruling"] == "bug":
            st = "stopped" if inf["minor"] else "awaiting_verification"  # minor: real, but correcting it flips no result
        elif inf["ruling"] == "not a bug":
            st = "not_a_bug"
        elif inf["complete"]:
            st = "under_review"
        else:
            st = "investigating"
        hv = None
        if vd and vd["decision"] in ("accept", "reject"):
            hv = {
                "by": a.verifier,
                "finding_real": vd["decision"] == "accept",
                "finding_date": vd["date"],
                "correction_ok": (send["decision"] == "send") if send else None,
                "correction_date": send["date"] if send else None,
                "note": None,
            }  # the human's free-text reasons are not published
        fvid = have(f"fixes/{fx['id']}/evidence/key.mp4") if fx else None
        cvid = have(f"cases/{cid}/evidence/key.mp4")
        videos = (
            {"side_by_side": fvid, "made_with": "correction", "note": "as is (left) | with the fix (right)"}
            if fvid
            else {
                "side_by_side": cvid,
                "made_with": "demo",
                "note": "as is (left) | with the demo correction (right); provisional",
            }
            if cvid
            else None
        )
        correction = None
        if fx:
            correction = {
                "id": fx["id"],
                "status": fx["status"],
                # send.diff: the fix is in a companion repository, and fix.diff only stands in for it here
                "diff": have(f"fixes/{fx['id']}/send.diff") or have(f"fixes/{fx['id']}/fix.diff"),
                "branch": None,  # the local branch name means nothing outside the workspace
                "review": {
                    "outcome": fx["reviewer"],
                    "by": "Reviewer (agent)",
                    "summary": "; ".join(
                        x for x in (fx["reviewer_answers"], "returned once before" if fx["returned_once"] else None) if x
                    )
                    or None,
                }
                if fx["reviewer"]
                else None,
                "cost_pct": fx["_cost"],
                "level": fx["level"],
            }
        links = [
            {"label": lbl, "href": h}
            for lbl, h in (
                ("case", have(f"cases/{cid}/case.md")),
                ("Judge's ruling", have(f"cases/{cid}/ruling.md")),
                ("fix", have(f"fixes/{fx['id']}/fix.md") if fx else None),
                ("review", have(f"fixes/{fx['id']}/fix_review.md") if fx else None),
            )
            if h
        ]
        findings.append(
            {
                "id": cid,
                "title": inf["title"],
                "claim": inf["claim"],
                "status": st,
                "explanation": have(f"cases/{cid}/explanation.html"),
                "videos": videos,
                "human_verification": hv,
                "correction": correction,
                "upstream_pr": {
                    "url": prs[fx["id"]],
                    "state": None,
                    "created_at": None,
                    "merged_at": None,
                    "closed_at": None,
                    "author": None,
                    "last_checked": None,
                }
                if fx and fx["id"] in prs
                else None,
                "contributor": a.contributor,
                "links": links,
            }
        )

    fwinfo = state.get("framework") or {}
    cf = HERE / "candidates.md"
    run = {
        "id": run_id,
        "framework": {"id": man["id"], "version": fwinfo.get("version") or man["version"], "commit": fwinfo.get("commit")},
        "agents": agents,
        "contributor": a.contributor,
        "status": "finished"
        if a.ended
        or (cf.is_file() and re.search(r"^Top:\s*none", cf.read_text(), re.M))
        or (findings and all(f["status"] in ENDED for f in findings) and not any(p["status"] == "running" for p in phases))
        else "active",
        "started": min(starts, key=lambda t: str(utc(t)) if len(t) > 10 else t + "T00:00:00Z") if starts else None,
        "updated": max(
            [p.get("ended") or p.get("started") for p in phases if p.get("ended") or p.get("started")] or [None],
            key=lambda t: (when(t) is not None, when(t) or datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)),
        ),
        "simulator": simulator,
        "phases": phases,
        "findings": findings,
        "candidates": [
            {
                "id": f"{k['id']}" + (f" (round {k['round']})" if len({x["round"] for x in candidates}) > 1 else ""),
                "title": k["title"],
            }
            for k in candidates
        ]
        or None,
        "framework_detail": {
            "candidates": candidates,
            "cases": d_cases,
            "fixes": [{k: v for k, v in f.items() if not k.startswith("_")} for f in d_fixes.values()],
        },
        "results_dir": None if a.record_only else rd,
        "note": a.note,
    }
    for ph in phases:  # times in UTC, as the PR tracker writes them; no costs
        ph["started"], ph["ended"] = utc(ph.get("started")), utc(ph.get("ended"))
        for la in ph.get("launches") or []:
            la["start"], la["end"] = utc(la.get("start")), utc(la.get("end"))
    run["started"], run["updated"] = utc(run["started"]), utc(run["updated"])
    if simulator is None:
        run.pop("simulator")

    rec = (
        old
        if (
            old and old.get("schema_version") == 2 and old.get("benchmark") == a.benchmark and str(old.get("case")) == str(a.case)
        )
        else {"schema_version": 2, "benchmark": a.benchmark, "case": str(a.case), "scene": None, "notes": None, "runs": []}
    )
    scenes = sorted(p.name for p in (WS / "cases").iterdir() if p.is_dir()) if (WS / "cases").is_dir() else []
    rec["scene"] = rec.get("scene") or (scenes[0] if len(scenes) == 1 else None)
    tracked = {
        (f.get("upstream_pr") or {}).get("url"): f["upstream_pr"]
        for r in rec["runs"]
        for f in r.get("findings", [])
        if (f.get("upstream_pr") or {}).get("url")
    }
    for f in findings:  # what tools/track_prs.py already read about the same PR is kept
        if f["upstream_pr"] and f["upstream_pr"]["url"] in tracked:
            f["upstream_pr"] = tracked[f["upstream_pr"]["url"]]
    rec["runs"] = [r for r in rec["runs"] if r["id"] != run_id] + [run]
    rec_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(rec, indent=2, ensure_ascii=False)
    rec_path.write_text(publishable(text, "the progress record") + "\n", encoding="utf-8")
    print(f"record: {rec_path}")
    start = main_ref(repo) if not a.record_out else None
    if start:
        files = " ".join(shlex.quote(x) for x in (rec_path.relative_to(repo).as_posix(), rd if not a.record_only else None) if x)
        at = f"git -C {shlex.quote(str(repo))}"
        print(
            "To send it, after tools/validate.py passes, put it on a branch of its own (a pull request holds one run and "
            f"nothing else):\n  {at} switch --no-track -c run/{a.benchmark}-{run_id} {start}\n  {at} add {files}\n"
            f'  {at} commit -m "{a.benchmark} / {slug(a.case)}: run {run_id}" -- {files}'
        )
    urls = finding_page_urls(a.benchmark, a.case, run_id, findings)
    if urls:
        lines = "".join(f"  {fid}: {url}\n" for fid, url in urls)
        print(
            "Expected live finding page(s) once the SolveSim2Real PR merges:\n"
            f"{lines}"
            "Tip: add a one-line link to the interactive explanation page in the upstream PR description once merged."
        )
    if REMOVED:
        print(
            "export.py: credentials were found in the workspace and removed from the export:\n"
            + "".join(f"  {x}\n" for x in dict.fromkeys(REMOVED))
            + "They are still in the workspace and its agent transcripts: revoke any that was shared or published.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
