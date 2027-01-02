#!/usr/bin/env python3
"""launch.py ROLE [--case ID] [--fix ID] [--note TEXT] [--agent ID] [--model M] [--dry-run]: run one PJL role as its own
coding-agent process.

Run from the workspace root (the directory that contains pjl/ and agents/), with any python3.  ROLE is uplift, scout,
investigator, judge, corrector or reviewer; pjl/<role>.md must exist.  The agent and model of the role's slot are the
user's choice saved by pjl/choose_agents.py in pjl/agent_choice.json (or --agent/--model, or $PJL_AGENT/$PJL_MODEL, for
this launch only).  If the slot is unset, launch.py asks on a terminal (choose_agents.py) and fails without one; it
never picks an agent by itself.  The command template of the chosen agent comes from the shared library
agents/agents.json (or the user's custom template); agents/agentlib.py starts it non-interactively with cwd = the
workspace root, one role at a time (flock on pjl/logs/.lock).

Logs in pjl/logs/: <role>-NN.jsonl (agent stdout), <role>-NN.err (stderr), <role>-NN.txt (the final message), and one
line per launch in launches.jsonl (phase = role, nn, case, fix, round (Scout only: the number of the first "Round NN" in
its --note, which export.py records; null without one), slot, agent, program, model, tested, start, end, seconds,
exit, cmd without the prompt, cost_usd and tokens when the agent reports them).  The prompt ends by asking the agent to
stop its background jobs before its final message: an agent CLI does not exit while a job it started still runs.
The investigator, judge and corrector need --case, the reviewer --fix; the judge's and corrector's case and the
reviewer's fix must exist (checked also with --dry-run).  The corrector and the reviewer are not launched when the fix's
review is already final (`## outcome` of pjl/fixes/<fix>/fix_review.md is approve or reject; the corrector's fix is the
one of its case's round, <scene>-RNN -> <scene>-FNN): there is nothing left for them to do.  --force launches anyway.
Prints the .txt path; exits with the agent's exit code (2 bad arguments or no agent chosen, 3 another role is running,
124 the role was stopped at its hard limit: README, "Workspace settings").
"""

from __future__ import annotations

import argparse
import contextlib
import datetime
import importlib.util
import json
import os
import re
import signal
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path
from types import FrameType, ModuleType
from typing import Any

ROLES = ("uplift", "scout", "investigator", "judge", "corrector", "reviewer")
NEEDS = {"investigator": "case", "judge": "case", "corrector": "case", "reviewer": "fix"}  # the id each role works on
MUST_EXIST = {"judge", "corrector", "reviewer"}  # the Investigator makes its case folder; the others need it


CASE_ID = re.compile(r"(.+)-R([0-9]{2})")
FIX_ID = re.compile(r"(.+)-F([0-9]{2})")
_DEFAULT_HELD_BACK = (
    'macOS runs this job at background priority: 10 to 40 times slower than normal (README, "Requirements"); start the '
    "agents from a terminal window, or wait until it ends"
)


def _load_common() -> ModuleType | None:
    p = Path(__file__).resolve().parent / "lib" / "common.py"
    if not p.is_file():
        return None
    spec = importlib.util.spec_from_file_location("pjl_launch_common", p)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_COMMON = _load_common()
HELD_BACK: str = str(getattr(_COMMON, "HELD_BACK", _DEFAULT_HELD_BACK))


def held_back() -> bool:
    """True on macOS when this process is throttled to background priority."""
    if _COMMON is not None:
        return bool(_COMMON.held_back())
    return False


def active_slots() -> int:
    """Active $PJL_SLOTS heavy-job slot count (default 1)."""
    if _COMMON is not None:
        return int(_COMMON.pjl_slots())
    raw = os.environ.get("PJL_SLOTS")
    if not raw:
        return 1
    try:
        return max(1, int(raw))
    except ValueError:
        return 1


def utc_now_iso() -> str:
    """Current UTC timestamp in ISO-8601 format (seconds precision)."""
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


@contextlib.contextmanager
def _signals_as_exit() -> Iterator[None]:
    if _COMMON is not None:
        with _COMMON.signals_as_exit():
            yield
        return

    def leave(signum: int, _frame: FrameType | None) -> None:
        raise SystemExit(128 + signum)

    old: dict[int, Any] = {}
    if threading.current_thread() is threading.main_thread():
        for sig in (signal.SIGTERM, signal.SIGHUP):
            if signal.getsignal(sig) is signal.SIG_DFL:
                old[sig] = signal.signal(sig, leave)
    try:
        yield
    finally:
        for number, handler in old.items():
            signal.signal(number, handler)


def check_ids(role: str, case: str | None, fix: str | None, pjl: Path) -> str | None:
    """-> an error message, or None: the role's ids are given, their folders exist where required, and --case/--fix
    name the same round."""
    need = NEEDS.get(role)
    if need and not (case if need == "case" else fix):
        return f"{role} needs --{need} <id>"
    for kind, x in (("case", case), ("fix", fix)):
        if not x:
            continue
        if kind == "case" and role == "investigator":
            continue  # Investigator's case folder may be created by the orchestrator just before launch
        if not (pjl / ("cases" if kind == "case" else "fixes") / x).is_dir():
            have = sorted(d.name for d in (pjl / ("cases" if kind == "case" else "fixes")).glob("*-[RF][0-9][0-9]") if d.is_dir())
            return f"no {kind} '{x}' in pjl/{'cases' if kind == 'case' else 'fixes'}/ (there: {', '.join(have) or 'none yet'})"
    if case and not CASE_ID.fullmatch(case):
        return f"--case '{case}' must be <scene>-R<NN>"
    if fix and not FIX_ID.fullmatch(fix):
        return f"--fix '{fix}' must be <scene>-F<NN>"
    if case and fix:
        mc, mf = CASE_ID.fullmatch(case), FIX_ID.fullmatch(fix)
        if mc and mf and mc.groups() != mf.groups():
            return f"--case '{case}' and --fix '{fix}' must be the same round: <scene>-R<NN> and <scene>-F<NN>"
    return None


def review_outcome(pjl: Path, fix: str) -> str | None:
    """-> the first line of `## outcome` in pjl/fixes/<fix>/fix_review.md, or None when there is no review yet."""
    f = pjl / "fixes" / fix / "fix_review.md"
    if not f.is_file():
        return None
    lines = f.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "## outcome":
            return next((x.strip() for x in lines[i + 1 :] if x.strip()), None)
    return None


def check_final(role: str, case: str | None, fix: str | None, pjl: Path) -> str | None:
    """-> an error message, or None: a corrector or reviewer launched on a fix whose review is already final."""
    if role == "corrector" and case:
        fix = re.sub(r"-R(\d+)$", r"-F\1", case)
    if role not in ("corrector", "reviewer") or not fix:
        return None
    out = review_outcome(pjl, fix)
    if out in ("approve", "reject"):
        return (
            f"the review of {fix} is final (## outcome: {out} in pjl/fixes/{fix}/fix_review.md): "
            f"no {role} is needed; --force launches anyway"
        )
    return None


def stage(role: str, case: str | None, fix: str | None, pjl: Path) -> str | None:
    """-> the sentence that tells a role which of its launches this is, or None for a first one."""
    cd = pjl / "cases" / (case or "-")
    if role == "judge" and (cd / "verdict.md").is_file():
        return "The human's verdict is in: this launch only records its lesson."
    if role in ("investigator", "judge") and (cd / "review.md").is_file() and not (cd / "ruling.md").is_file():
        return "This launch is the return." if role == "investigator" else "This launch continues after the return."
    if role in ("corrector", "reviewer"):
        fix = fix or re.sub(r"-R(\d+)$", r"-F\1", case or "")
        if fix and review_outcome(pjl, fix) == "return":
            return "This launch is the return." if role == "corrector" else "This launch is the final ruling after the return."
        if fix and review_outcome(pjl, fix) is None and (pjl / "fixes" / fix / "hold.md").is_file():
            return "The human held the approved fix and asked for a change: hold.md in the fix directory."
    return None


def prompt_for(
    role: str,
    ws: Path,
    case: str | None = None,
    fix: str | None = None,
    note: str | None = None,
    stage: str | None = None,
    *,
    slots: int | None = None,
    started_at: str | None = None,
) -> str:
    slot_count = active_slots() if slots is None else max(1, slots)
    start_utc = utc_now_iso() if started_at is None else started_at
    return " ".join(
        x
        for x in (
            f"You are the {role.capitalize()} for the Physicist–Judge Loop.",
            f"Workspace: {ws}.",
            f"Read pjl/{role}.md and follow it exactly.",
            case and f"Case: {case}.",
            fix and f"Fix: {fix}.",
            stage,
            note,
            f"Active heavy-job slots (PJL_SLOTS): {slot_count}.",
            f"Launch start (UTC): {start_utc}.",
            "Write only inside the workspace; follow the README's rules on what may be read or executed outside it.",
            (
                "Before your final message, stop every background job you started (watchers, servers, long runs): this process "
                "does not exit while one of them is still running. Stop them by their own task or process id, never by name (no "
                "`pkill -f`, no `killall`): other people's and other agents' processes run on this machine too."
            ),
            (
                "When done, stop; your final message is one short paragraph saying what you wrote and where, then one last line "
                "'framework_feedback: <what in the pjl/ instructions or tools slowed you down or was wrong, in general terms; "
                "none if nothing>'."
            ),
        )
        if x
    )


def mark_incomplete_runs(pjl: Path, since_epoch: float, *, reason: str = "launch interrupted") -> list[Path]:
    """Mark any partial run.json written since `since_epoch` (missing valid wall_s) explicitly as interrupted."""
    if _COMMON is None or not pjl.is_dir():
        return []
    marked: list[Path] = []
    cache_dir = pjl / "cache"
    for path in pjl.rglob("run.json"):
        if cache_dir in path.parents:
            continue
        try:
            if path.stat().st_mtime < since_epoch - 1.0:
                continue
        except OSError:
            continue
        data: object = None
        with contextlib.suppress(OSError, ValueError):
            data = json.loads(path.read_text(encoding="utf-8"))
        if _COMMON.is_complete_run_json(data):
            continue
        if isinstance(data, dict) and data.get("status") == "interrupted":
            continue
        _COMMON.mark_run_interrupted(path, reason=reason)
        marked.append(path)
    return marked


def _next_nn_from_logs(logs: Path, phase: str, before_files: set[str]) -> int:
    new_nums = []
    for p in logs.glob(f"{phase}-[0-9][0-9]*.jsonl"):
        if p.name in before_files:
            continue
        tail = p.stem[len(phase) + 1 :]
        if tail.isdigit():
            new_nums.append(int(tail))
    if new_nums:
        return max(new_nums)
    existing: list[int] = []
    for ext in ("jsonl", "md"):
        for p in logs.glob(f"{phase}-[0-9][0-9]*.{ext}"):
            tail = p.stem[len(phase) + 1 :]
            if tail.isdigit():
                existing.append(int(tail))
    launches = logs / "launches.jsonl"
    for line in launches.read_text(encoding="utf-8").splitlines() if launches.is_file() else []:
        with contextlib.suppress(ValueError):
            rec = json.loads(line)
            if isinstance(rec, dict) and rec.get("phase") == phase and isinstance(rec.get("nn"), int):
                existing.append(rec["nn"])
    return 1 + max(existing or [0])


def _record_interrupted_launch(
    logs: Path,
    phase: str,
    before_lines: int,
    before_files: set[str],
    record: dict[str, Any],
    agent: dict[str, Any],
    prog: str,
    model: str | None,
    start_local: str,
    elapsed: float,
    rc: int,
) -> None:
    launches = logs / "launches.jsonl"
    after_lines = len(launches.read_text(encoding="utf-8").splitlines()) if launches.is_file() else 0
    if after_lines > before_lines:
        return
    logs.mkdir(parents=True, exist_ok=True)
    rec = {
        "phase": phase,
        "nn": _next_nn_from_logs(logs, phase, before_files),
        **record,
        "agent": agent["id"],
        "program": Path(prog).name,
        "model": model or None,
        "tested": bool(agent.get("tested")),
        "start": start_local,
        "end": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
        "seconds": round(elapsed, 1),
        "exit": rc,
        "status": "interrupted",
        "interrupted": True,
    }
    with launches.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def round_of(note: str | None) -> int | None:
    """-> NN of the first "Round NN" in the Scout's note, or None."""
    m = re.search(r"\bRound (\d+)\b", note or "")
    return int(m.group(1)) if m else None


def choose_agents() -> ModuleType:
    spec = importlib.util.spec_from_file_location("pjl_choose_agents", Path(__file__).resolve().parent / "choose_agents.py")
    if spec is None or spec.loader is None:
        raise ImportError("pjl/choose_agents.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("role", choices=ROLES)
    ap.add_argument("--case", help="case id, e.g. <scene>-RNN")
    ap.add_argument("--fix", help="fix id, e.g. <scene>-FNN")
    ap.add_argument("--note", help="extra sentence appended to the prompt")
    ap.add_argument("--agent", help="agent id for this launch only (default: pjl/agent_choice.json)")
    ap.add_argument("--model", help="model for this launch only")
    ap.add_argument("--force", action="store_true", help="launch even when the fix's review is already final")
    ap.add_argument("--dry-run", action="store_true", help="print the chosen agent, the argv and the prompt, then exit")
    a = ap.parse_args()
    ws = Path.cwd().resolve()
    pjl = ws / "pjl"
    if not (pjl / f"{a.role}.md").is_file():
        print(
            f"launch.py: {pjl / (a.role + '.md')} not found (run from the workspace root, the folder that contains pjl/)",
            file=sys.stderr,
        )
        return 2
    bad = check_ids(a.role, a.case, a.fix, pjl) or (None if a.force else check_final(a.role, a.case, a.fix, pjl))
    if bad:
        print(f"launch.py: {bad}", file=sys.stderr)
        return 2
    ch = choose_agents()
    lib = ch.shared()
    try:
        agent, model = ch.role_agent(a.role, lib, a.agent, a.model)
    except ch.NotConfigured as e:
        print(f"launch.py: {e}", file=sys.stderr)
        return 2
    throttled = held_back()
    if throttled:
        print(f"launch.py: warning: {HELD_BACK}", file=sys.stderr)
    prompt = prompt_for(
        a.role,
        ws,
        a.case,
        a.fix,
        a.note,
        stage(a.role, a.case, a.fix, pjl),
        slots=active_slots(),
        started_at=utc_now_iso(),
    )
    ok = lib.installed(agent)
    prog = agent.get("program") or ((agent.get("template") or "").split() or ["?"])[0]
    if a.dry_run:
        argv, _ = lib.build_argv(agent, model, prompt, ws, pjl / "logs" / f"{a.role}-NN.final")
        print(
            f"slot: {a.role}",
            f"agent: {agent['id']} ({agent['name']}; {'tested' if agent.get('tested') else 'UNTESTED template'})",
            f"model: {model or '-'}",
            f"installed: {'yes' if ok else 'no'}",
            "argv: " + json.dumps(argv, ensure_ascii=False),
            "prompt:",
            prompt,
            sep="\n",
        )
        if not ok and lib.get(agent["id"]) is None:
            print(f"launch.py: agent '{agent['id']}' program '{prog}' not found on PATH (installed: no)", file=sys.stderr)
            return 2
        return 0
    if not ok:
        print(f"launch.py: agent '{agent['id']}' program '{prog}' not found on PATH (installed: no)", file=sys.stderr)
        return 2
    record: dict[str, Any] = {"slot": a.role, "case": a.case, "fix": a.fix}
    if a.role == "scout":
        record["round"] = round_of(a.note)
    if throttled:
        record["held_back"] = True
    logs = pjl / "logs"
    launches = logs / "launches.jsonl"
    before_lines = len(launches.read_text(encoding="utf-8").splitlines()) if launches.is_file() else 0
    before_files = {p.name for p in logs.glob(f"{a.role}-[0-9][0-9]*.jsonl")} if logs.is_dir() else set()
    t0, started_epoch = time.monotonic(), time.time()
    start_local = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    try:
        with _signals_as_exit():
            rc: int = lib.run(agent, model, prompt, ws, logs, a.role, record=record, timeout=ch.hard_limit(a.role, pjl))
    except (KeyboardInterrupt, SystemExit) as exc:
        rc = 130 if isinstance(exc, KeyboardInterrupt) else (exc.code if isinstance(exc.code, int) else 143)
        elapsed = time.monotonic() - t0
        _record_interrupted_launch(logs, a.role, before_lines, before_files, record, agent, prog, model, start_local, elapsed, rc)
        mark_incomplete_runs(pjl, started_epoch, reason=f"launch interrupted (exit {rc})")
        print(f"launch.py: {a.role} interrupted (exit {rc}) after {elapsed:.1f} s", file=sys.stderr)
        return rc
    if rc not in (0, 3):  # exit 3 = another role holds the lock; never touch its in-progress run.json
        mark_incomplete_runs(pjl, started_epoch, reason=f"role exited {rc}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
