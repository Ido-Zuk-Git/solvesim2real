#!/usr/bin/env python3
"""reader.py CASEDIR [--page FILE] [--agent ID] [--model M] [--dry-run]: the first-year reader test of an explanation.

Run from the workspace root (the directory that contains pjl/ and agents/).  Renders CASEDIR/explanation.html (or
--page) twice with pjl/render.py, as a reader first sees it (every <details> closed) and with every expander open,
into CASEDIR/runs/reader/NN/closed/ and .../open/; then starts a separate, small coding agent with pjl/reader.md, which
reads only those screenshots and writes CASEDIR/runs/reader/reader-NN.md: the argument retold in its own words and every
place where it got lost (while it works the file is called reader-NN.draft).  The report is a one-sided test
(formats.md, "explanation.html"): what it could not follow is a signal to act on; a report with no problems
proves nothing.  One run takes a few minutes (render twice, then the agent); the render lock is held only while rendering.

Agent and model: --agent/--model; else pjl/config.json "reader" {"agent", "model"}; a null agent means the agent of the
investigator slot (pjl/agent_choice.json), a null model the agent's small_model_hint in agents/agents.json (e.g. haiku
for Claude Code), also when the agent is chosen explicitly.  Logs (agent stdout, stderr, final message,
launches.jsonl) go to CASEDIR/runs/reader/, with their own lock,
so the reader can run while the Investigator's own launch holds pjl/logs/.lock.
Prints the report's path; exit codes: the agent's, 2 bad arguments or no agent, 4 the render failed.
"""

import argparse
import importlib.util
import json
import subprocess
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

HERE = Path(__file__).resolve().parent


def choose_agents() -> ModuleType:
    spec = importlib.util.spec_from_file_location("pjl_choose_agents", HERE / "choose_agents.py")
    if spec is None or spec.loader is None:
        raise ImportError("pjl/choose_agents.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reader_agent(
    ch: ModuleType, lib: ModuleType, agent: str | None = None, model: str | None = None
) -> tuple[dict[str, Any], str | None]:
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
        model = model or a.get("small_model_hint")
    else:
        a, inv_model = ch.role_agent("investigator", lib, interactive=False)
        model = model or a.get("small_model_hint") or inv_model
    if lib.needs_model(a) and not model:
        raise ch.NotConfigured(f"agent '{a['id']}' needs a model for the reader: set pjl/config.json reader.model or --model")
    return a, model


def next_reader_number(logs: Path, lib: ModuleType | None = None) -> int:
    """The next reader run number, from the shared agentlib numbering of reports (.md) and transcripts (.jsonl)."""
    lib = lib or choose_agents().shared()
    n: int = lib.next_run_number(logs, "reader")
    return n


def page_placeholders(page: Path) -> list[str]:
    """Return unfilled template placeholders in page using render.py's detector when render.py is alongside reader.py."""
    render_py = HERE / "render.py"
    if not render_py.is_file():
        return []
    spec = importlib.util.spec_from_file_location("pjl_render_placeholders", render_py)
    if spec is None or spec.loader is None:
        return []
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    found: list[str] = mod.find_placeholders(page.read_text(encoding="utf-8", errors="replace"))
    return found


def _render_placeholders(stdout: str) -> list[str]:
    """Extract unfilled_placeholders from render.py's JSON stdout, if present."""
    try:
        data = json.loads(stdout)
    except ValueError:
        return []
    vals = data.get("unfilled_placeholders") if isinstance(data, dict) else None
    return [str(x) for x in vals] if isinstance(vals, list) else []


def _warn_placeholders(page: Path, items: list[str], warned: set[str]) -> None:
    fresh = [x for x in items if x not in warned]
    if fresh:
        warned.update(fresh)
        print(f"reader.py: warning: unfilled template placeholder(s) in {page}: {', '.join(fresh)}", file=sys.stderr)


def render(page: Path, out: Path, extra: list[str], warned: set[str] | None = None) -> list[Path] | None:
    r = subprocess.run(
        [sys.executable, str(HERE / "render.py"), str(page), "--out", str(out), *extra],
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode:
        sys.stderr.write(r.stdout + r.stderr)
        return None
    _warn_placeholders(page, _render_placeholders(r.stdout), warned if warned is not None else set())
    return sorted(Path(out).glob("page_*.png"))


def main() -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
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
    warned: set[str] = set()
    _warn_placeholders(page, page_placeholders(page), warned)
    ch = choose_agents()
    lib = ch.shared()
    try:
        agent, model = reader_agent(ch, lib, a.agent, a.model)
    except ch.NotConfigured as e:
        print(f"reader.py: {e}", file=sys.stderr)
        return 2
    logs = case / "runs" / "reader"
    nn = next_reader_number(logs, lib)
    shots = logs / f"{nn:02d}"
    report = logs / f"reader-{nn:02d}.md"
    draft = logs / f"reader-{nn:02d}.draft"  # renamed when the reader has ended: a report that is there is whole
    prompt = " ".join(
        (
            f"Read {HERE / 'reader.md'} and follow it exactly.",
            f"Pass 1 screenshots (expanders closed), in order: {shots / 'closed'}/page_NN.png.",
            f"Pass 2 screenshots (expanders open), in order: {shots / 'open'}/page_NN.png.",
            f"Write your report to {draft}.",
            "Open no other file and run no command other than reading those images and writing the report.",
        )
    )
    if a.dry_run:
        print(f"agent: {agent['id']}", f"model: {model or '-'}", f"report: {report}", "prompt:", prompt, sep="\n")
        return 0
    closed = render(page, shots / "closed", [], warned)
    opened = render(page, shots / "open", ["--open-details"], warned)
    if not closed or not opened:
        print("reader.py: rendering the page failed (see above)", file=sys.stderr)
        return 4
    rc = lib.run(
        agent,
        model,
        prompt,
        ws,
        logs,
        "reader",
        record={"page": str(page), "report": str(report)},
        timeout=ch.hard_limit("reader", HERE),
    )
    if draft.is_file():
        draft.replace(report)
    print(report if report.is_file() else f"reader.py: the reader wrote no report (exit {rc}); see {logs}")
    return rc if report.is_file() else (rc or 1)


if __name__ == "__main__":
    sys.exit(main())
