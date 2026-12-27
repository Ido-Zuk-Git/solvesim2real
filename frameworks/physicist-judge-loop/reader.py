#!/usr/bin/env python3
"""reader.py CASEDIR [--page FILE] [--agent ID] [--model M] [--dry-run]: the first-year reader test of an explanation.

Run from the workspace root (the directory that contains pjl/ and agents/).  Renders CASEDIR/explanation.html (or
--page) twice with pjl/render.py, as a reader first sees it (every <details> closed) and with every expander open,
into CASEDIR/runs/reader/NN/closed/ and .../open/; then starts a separate, small coding agent with pjl/reader.md, which
reads only those screenshots and writes CASEDIR/runs/reader/reader-NN.md: the argument retold in its own words and every
place where it got lost.  The report is a one-sided test (formats.md, "explanation.html"): what it could not follow is
a signal to act on; a report with no problems proves nothing.  One run takes a few minutes (render twice, then the
agent); the render lock is held only while rendering.

Agent and model: --agent/--model; else pjl/config.json "reader" {"agent", "model"}; a null agent means the agent of the
investigator slot (pjl/agent_choice.json), a null model the agent's small_model_hint in agents/agents.json (e.g. haiku
for Claude Code).  Logs (agent stdout, stderr, final message, launches.jsonl) go to CASEDIR/runs/reader/, with their
own lock, so the reader can run while the Investigator's own launch holds pjl/logs/.lock.
Prints the report's path; exit codes: the agent's, 2 bad arguments or no agent, 4 the render failed.
"""
import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def choose_agents():
    spec = importlib.util.spec_from_file_location("pjl_choose_agents", HERE / "choose_agents.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reader_agent(ch, lib, agent=None, model=None):
    """-> (agent dict, model): flags, else config.json "reader", else the investigator's agent and its small model."""
    try:
        conf = json.loads((HERE / "config.json").read_text(encoding="utf-8")).get("reader") or {}
    except (OSError, ValueError):
        conf = {}
    agent, model = agent or conf.get("agent"), model or conf.get("model")
    if agent:
        a = ch.agent_for(agent, ch.load(), lib)
        if not a:
            raise ch.NotConfigured(f"unknown agent '{agent}' (known: {[x['id'] for x in lib.known_agents()]})")
    else:
        a, inv_model = ch.role_agent("investigator", lib, interactive=False)
        model = model or a.get("small_model_hint") or inv_model
    if lib.needs_model(a) and not model:
        raise ch.NotConfigured(f"agent '{a['id']}' needs a model for the reader: set pjl/config.json reader.model or --model")
    return a, model


def budget_timeout(role, pjl):
    """-> the timeout in seconds from pjl/config.json budget_minutes, or None (no timeout)."""
    try:
        cfg = json.loads((pjl / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}
    if not isinstance(cfg, dict) or "budget_minutes" not in cfg:
        minutes = None
    elif isinstance(cfg["budget_minutes"], dict):
        minutes = cfg["budget_minutes"].get(role)
    else:
        minutes = None
    if isinstance(minutes, bool) or not isinstance(minutes, (int, float)) or minutes <= 0:
        return None
    return minutes * 60


def render(page, out, extra):
    r = subprocess.run([sys.executable, str(HERE / "render.py"), str(page), "--out", str(out), *extra],
                       capture_output=True, text=True)
    if r.returncode:
        sys.stderr.write(r.stdout + r.stderr)
        return None
    return sorted(Path(out).glob("page_*.png"))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], epilog=__doc__.split("\n\n", 1)[1],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("casedir", help="the case directory (pjl/cases/<scene>-RNN), or any directory to write runs/reader/ in")
    ap.add_argument("--page", help="the page to read (default CASEDIR/explanation.html)")
    ap.add_argument("--agent", help="agent id for the reader (default: see above)")
    ap.add_argument("--model", help="model for the reader")
    ap.add_argument("--dry-run", action="store_true", help="print the agent, model and prompt; render nothing, start nothing")
    a = ap.parse_args()
    ws = Path.cwd().resolve()
    case = Path(a.casedir).resolve()
    page = Path(a.page).resolve() if a.page else case / "explanation.html"
    if not page.is_file():
        print(f"reader.py: {page}: no such file", file=sys.stderr)
        return 2
    ch = choose_agents()
    lib = ch.shared()
    try:
        agent, model = reader_agent(ch, lib, a.agent, a.model)
    except ch.NotConfigured as e:
        print(f"reader.py: {e}", file=sys.stderr)
        return 2
    logs = case / "runs" / "reader"
    nn = 1 + max([int(p.stem.split("-")[1]) for p in logs.glob("reader-[0-9][0-9].md")] or [0])
    shots = logs / f"{nn:02d}"
    report = logs / f"reader-{nn:02d}.md"
    prompt = " ".join((
        f"Read {HERE / 'reader.md'} and follow it exactly.",
        f"Pass 1 screenshots (expanders closed), in order: {shots / 'closed'}/page_NN.png.",
        f"Pass 2 screenshots (expanders open), in order: {shots / 'open'}/page_NN.png.",
        f"Write your report to {report}.",
        "Open no other file and run no command other than reading those images and writing the report."))
    if a.dry_run:
        print(f"agent: {agent['id']}", f"model: {model or '-'}", f"report: {report}", "prompt:", prompt, sep="\n")
        return 0
    closed = render(page, shots / "closed", [])
    opened = render(page, shots / "open", ["--open-details"])
    if not closed or not opened:
        print("reader.py: rendering the page failed (see above)", file=sys.stderr)
        return 4
    rc = lib.run(agent, model, prompt, ws, logs, "reader", record={"page": str(page), "report": str(report)},
                 timeout=budget_timeout("reader", HERE))
    print(report if report.is_file() else f"reader.py: the reader wrote no report (exit {rc}); see {logs}")
    return rc if report.is_file() else (rc or 1)


if __name__ == "__main__":
    sys.exit(main())
