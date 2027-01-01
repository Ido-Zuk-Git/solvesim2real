#!/usr/bin/env python3
"""Create a workspace for one framework run.

    python3 tools/init_workspace.py WORKSPACE --framework ID --benchmark ID --case CASE [--no-setup]
    python3 tools/init_workspace.py WORKSPACE --framework ID --no-simulation     (framework development only)

Copies frameworks/<ID>/ into WORKSPACE/<workspace_dir> (from the framework's framework.json; `pjl` for the
Physicist–Judge Loop) and the shared library of agent command templates (agents/) into WORKSPACE/agents/, and writes
WORKSPACE/.solvesim2real.json (framework id, version, the repository commit it was copied from; the exporter copies
these into the progress record) and WORKSPACE/SIMULATION.json, the pointer to the simulation the framework is to work
on: the registry entry of the benchmark (without its case list, with its `simulator_repo` URL) and of the case; a
framework's first role starts from it.  It also lists `known_findings`: what the runs in registry/progress/ already
found on the same simulator (any case, of any benchmark) or on the benchmark's other repositories (its own, and its
`upstream_repos`), so that a run does not find it again; the title and claim only for runs whose texts a maintainer
has read as they are now (registry/vouched.json). --benchmark and --case are required (unless --no-simulation, for
working on a framework itself). CASE is the case id; its name, or its id in any letter case, is accepted when only one
case has it. Then, on a terminal, runs the framework's own `setup` command (framework.json), in which the framework
asks you which coding agent and model fills each of its agent slots; choosing agents is the framework's job, not this
tool's. With --no-setup, or without a terminal (a coding agent's shell), it prints that command and its
non-interactive form instead, to be filled in with the user's answers.
WORKSPACE may exist but must not already hold <workspace_dir>/ or agents/.
"""

from __future__ import annotations

import argparse
import datetime
import difflib
import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "tools"))
import ss2r_registry as R  # noqa: E402
from ss2r_registry import known_repos, repo_key  # noqa: E402

SKIP = shutil.ignore_patterns("__pycache__", "*.pyc", ".render-libs", "logs", "agent_choice.json")


def repo_commit() -> dict[str, Any]:
    try:
        c = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=False)
        d = subprocess.run(["git", "status", "--porcelain"], cwd=REPO, capture_output=True, text=True, check=False)
    except OSError:
        return {"commit": None, "dirty": None}
    return {
        "commit": (c.stdout.strip() or None) if c.returncode == 0 else None,
        "dirty": bool(d.stdout.strip()) if d.returncode == 0 else None,
    }


def find_case(cases: list[dict[str, Any]], q: str) -> tuple[dict[str, Any] | None, str | None]:
    """The case whose id is q; else the one case whose id matches q ignoring letter case, or whose name is q (ignoring
    letter case).  -> (case, None) or (None, a hint naming close ids and names)."""
    q = str(q)
    exact = [c for c in cases if str(c.get("id")) == q]
    if exact:
        return exact[0], None
    loose = [c for c in cases if str(c.get("id")).lower() == q.lower() or str(c.get("name") or "").lower() == q.lower()]
    if len(loose) == 1:
        return loose[0], None
    if len(loose) > 1:
        return None, "; it matches several cases, give the id: " + ", ".join(str(c["id"]) for c in loose[:8])
    keys: dict[str, str] = {}
    for c in cases:
        keys.setdefault(str(c.get("id")).lower(), str(c.get("id")))
        if c.get("name"):
            keys.setdefault(str(c["name"]).lower(), f'{c["id"]} ("{c["name"]}")')
    close = difflib.get_close_matches(q.lower(), list(keys), n=6, cutoff=0.5)
    return None, (
        "; close matches: " + ", ".join(dict.fromkeys(keys[k] for k in close))
    ) if close else f"; it has {len(cases)} cases (registry file, cases[].id)"


def known_findings(reg: R.Registry, benchmark: dict[str, Any]) -> list[dict[str, Any]]:
    """The findings of every run recorded on a repository that a run on this benchmark may work on (known_repos: its
    simulator's, its own, its upstream_repos), whatever the case or benchmark: the same code is behind them all.  Their
    states are those of this checkout.  The list is read by agents that can run commands, and a contributor wrote its
    texts: title and claim are given only for the runs in registry/vouched.json, and only while they are the texts a
    maintainer has read; for the others both are null."""
    want = known_repos(benchmark)
    out: list[dict[str, Any]] = []
    for (bid, cid), rec in sorted(reg.progress.items()):
        for run in rec.get("runs") or []:
            repo = (run.get("simulator") or {}).get("repo") or (reg.benchmarks.get(bid) or {}).get("simulator_repo")
            if repo_key(repo) not in want:
                continue
            read = reg.has_read(f"{bid}/{R.slug(cid)}/{run.get('id')}", run)
            for f in run.get("findings") or []:
                pr = f.get("upstream_pr") or {}
                out.append(
                    {
                        "id": f.get("id"),
                        "benchmark": bid,
                        "case": cid,
                        "run": run.get("id"),
                        "title": f.get("title") if read else None,
                        "claim": f.get("claim") if read else None,
                        "status": f.get("status"),
                        "upstream_pr": {"url": pr["url"], "state": pr.get("state")} if pr.get("url") else None,
                    }
                )
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("workspace", type=Path)
    ap.add_argument("--framework", required=True, help="framework id (a folder under frameworks/)")
    ap.add_argument("--benchmark", help="registry benchmark id of the simulation to work on (with --case)")
    ap.add_argument("--case", help="case id within that benchmark (with --benchmark)")
    ap.add_argument("--no-setup", action="store_true", help="do not run the framework's agent setup now")
    ap.add_argument(
        "--no-simulation",
        action="store_true",
        help="no SIMULATION.json: a workspace for developing the framework itself, not for a run",
    )
    a = ap.parse_args(argv)
    pointer = None
    if bool(a.benchmark) != bool(a.case):
        ap.error("--benchmark and --case go together")
    if not a.benchmark and not a.no_simulation:
        ap.error(
            "which simulation? give --benchmark ID --case CASE (the framework's first role starts from that "
            "pointer, SIMULATION.json); --no-simulation only to work on a framework itself"
        )
    if a.benchmark:
        reg = R.Registry(REPO).load(frameworks=False)
        b = reg.benchmarks.get(a.benchmark)
        if b is None:
            ap.error(f"no benchmark '{a.benchmark}' in registry/benchmarks/; known: " + ", ".join(sorted(reg.benchmarks)))
        case, err = find_case(b.get("cases") or [], a.case)
        if case is None:
            ap.error(f"benchmark '{a.benchmark}' has no case '{a.case}'{err}")
        pointer = {
            "benchmark": {k: v for k, v in b.items() if k != "cases"},
            "case": case,
            "registry": {"benchmark_file": f"registry/benchmarks/{a.benchmark}.json"},
            "known_findings": known_findings(reg, b),
        }
    fw = REPO / "frameworks" / a.framework
    try:
        man = json.loads((fw / "framework.json").read_text(encoding="utf-8"))
    except OSError:
        known = sorted(p.parent.name for p in (REPO / "frameworks").glob("*/framework.json"))
        ap.error(f"no framework '{a.framework}' (known: {known})")
    ws = a.workspace.resolve()
    dest = ws / man["workspace_dir"]
    if dest.exists() or (ws / "agents").exists():
        ap.error(f"{dest} or {ws / 'agents'} already exists: use a new workspace")
    ws.mkdir(parents=True, exist_ok=True)
    shutil.copytree(fw, dest, ignore=SKIP)
    shutil.copytree(REPO / "agents", ws / "agents", ignore=SKIP)
    state = {
        "framework": {"id": man["id"], "version": man["version"], **repo_commit()},
        "workspace_dir": man["workspace_dir"],
        "created": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    (ws / ".solvesim2real.json").write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    if pointer:
        (ws / "SIMULATION.json").write_text(json.dumps(pointer, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(
            f"pointed at {a.benchmark} / {a.case}: SIMULATION.json "
            f"({len(pointer['known_findings'])} known findings on this simulator)"
        )
    print(f"workspace {ws}: {man['name']} {man['version']} in {man['workspace_dir']}/, agent templates in agents/")
    setup = man.get("setup")
    if setup and not a.no_setup and sys.stdin.isatty() and sys.stdout.isatty():
        print(f"{man['name']} now asks which coding agent and model to use for each of its agent slots.")
        rc = subprocess.run(shlex.split(setup), cwd=ws, check=False).returncode
        if rc:
            print(f"agent setup did not finish; run it later in the workspace: {setup}")
    elif setup:
        print(f"next, in the workspace, choose the agents: {setup}")
        if man.get("setup_noninteractive"):
            print(
                "  without a terminal (a coding agent's shell), ask the user which agent and model for each slot, then run: "
                + man["setup_noninteractive"]
            )
    print(f"then: cd {ws}; read {man['workspace_dir']}/{man['readme']}; try: {man['dry_run']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
