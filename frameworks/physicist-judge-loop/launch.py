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

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path
from types import ModuleType

ROLES = ("uplift", "scout", "investigator", "judge", "corrector", "reviewer")
NEEDS = {"investigator": "case", "judge": "case", "corrector": "case", "reviewer": "fix"}  # the id each role works on
MUST_EXIST = {"judge", "corrector", "reviewer"}  # the Investigator makes its case folder; the others need it


CASE_ID = re.compile(r"(.+)-R([0-9]{2})")
FIX_ID = re.compile(r"(.+)-F([0-9]{2})")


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
    role: str, ws: Path, case: str | None = None, fix: str | None = None, note: str | None = None, stage: str | None = None
) -> str:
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
    prompt = prompt_for(a.role, ws, a.case, a.fix, a.note, stage(a.role, a.case, a.fix, pjl))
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
    record = {"slot": a.role, "case": a.case, "fix": a.fix}
    if a.role == "scout":
        record["round"] = round_of(a.note)
    rc: int = lib.run(agent, model, prompt, ws, pjl / "logs", a.role, record=record, timeout=ch.hard_limit(a.role, pjl))
    return rc


if __name__ == "__main__":
    sys.exit(main())
