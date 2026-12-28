#!/usr/bin/env python3
"""choose_agents.py: ask the user which coding agent and model fills each agent slot of the Physicist–Judge Loop.

    python3 pjl/choose_agents.py                         ask (on a terminal), showing the suggestions of framework.json
    python3 pjl/choose_agents.py --accept-suggestions --slot orchestrator=human
    python3 pjl/choose_agents.py --all claude-code:opus --slot judge=codex:<model> --slot orchestrator=claude-code:<model>
    python3 pjl/choose_agents.py --template mycli='mycli --model {model} {prompt}' --all mycli:<model> --slot orchestrator=human
    python3 pjl/choose_agents.py --show

Run from the workspace root.  The slots are the framework's agent signature (framework.json `agent_signature`): the
orchestrator (the outer agent or person that launches the roles; not started by the framework, so you state what it
is, or `human`) and one slot per role (uplift, scout, investigator, judge, corrector, reviewer), each started by
pjl/launch.py.  Suggestions are only a starting point.  The answer is saved in pjl/agent_choice.json; launch.py reads
it, and the exporter copies it into the progress record (the website shows it).  Environment alternative to the flags:
$PJL_AGENTS="all=claude-code:opus,orchestrator=human,judge=codex:<model>".  The command templates of known agent CLIs
come from the shared library agents/agents.json (python3 agents/agentlib.py list).  Exit 2 when a slot stays unset.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

HERE = Path(__file__).resolve().parent  # pjl/ in a workspace
WS = HERE.parent
CONFIG = HERE / "agent_choice.json"
HARD_LIMIT_FACTOR = 3  # hard_limit()


class NotConfigured(Exception):  # noqa: N818  # launch.py and reader.py catch it by this name
    pass


def manifest() -> dict[str, Any]:
    m: dict[str, Any] = json.loads((HERE / "framework.json").read_text(encoding="utf-8"))
    return m


def signature() -> list[dict[str, Any]]:
    slots: list[dict[str, Any]] = manifest()["agent_signature"]
    return slots


def shared() -> ModuleType:
    f = WS / "agents" / "agentlib.py"
    if not f.is_file():
        sys.exit(f"{f} not found: the workspace needs the shared agent library (tools/init_workspace.py copies it)")
    spec = importlib.util.spec_from_file_location("ss2r_agentlib", f)
    if spec is None or spec.loader is None:
        raise ImportError(str(f))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load() -> dict[str, Any]:
    if not CONFIG.is_file():
        return {"framework": manifest()["id"], "slots": {}, "custom": {}}
    cfg: dict[str, Any] = json.loads(CONFIG.read_text(encoding="utf-8"))
    return cfg


def save(cfg: dict[str, Any]) -> None:
    CONFIG.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def agent_for(cli: str, cfg: dict[str, Any], lib: ModuleType) -> dict[str, Any] | None:
    a: dict[str, Any] | None = lib.get(cli)
    if a:
        return a
    t = (cfg.get("custom") or {}).get(cli)
    if not t:
        return None
    try:
        made: dict[str, Any] = lib.custom(cli, t.get("template", ""), t.get("output", "text"))
        return made
    except (ValueError, KeyError, TypeError, AttributeError):
        return None


def check(cfg: dict[str, Any], lib: ModuleType) -> list[str]:
    """Problems with a choice: unset slots, unknown agents for launched slots, missing models."""
    out = []
    for s in signature():
        c = (cfg.get("slots") or {}).get(s["id"])
        if not c or not c.get("cli"):
            out.append(f"{s['id']}: not chosen")
            continue
        if s["launched_by"] == "user":
            if c["cli"] != "human" and not c.get("model"):
                out.append(f"{s['id']}: model missing (or use 'human')")
            continue
        a = agent_for(c["cli"], cfg, lib)
        if not a:
            if (cfg.get("custom") or {}).get(c["cli"]) is not None:
                out.append(f"{s['id']}: custom agent '{c['cli']}' has an invalid template (must contain {{prompt}})")
            else:
                out.append(
                    f"{s['id']}: unknown agent '{c['cli']}' (known: {[x['id'] for x in lib.known_agents()]}; or add --template)"
                )
        elif lib.needs_model(a) and not c.get("model"):
            out.append(f"{s['id']}: agent '{c['cli']}' needs a model")
    return out


def parse_specs(specs: list[str], cfg: dict[str, Any]) -> None:
    ids = [s["id"] for s in signature()]
    roles = [s["id"] for s in signature() if s["launched_by"] == "framework"]
    for spec in specs:
        slot, _, val = spec.partition("=")
        cli, _, model = val.partition(":")
        targets = roles if slot == "all" else [slot]
        if slot != "all" and slot not in ids:
            raise SystemExit(f"choose_agents.py: unknown slot '{slot}' (slots: {ids}, or all)")
        for t in targets:
            cfg.setdefault("slots", {})[t] = {"cli": cli, "model": model or None}


def ask_all(  # noqa: C901
    cfg: dict[str, Any], lib: ModuleType, ask: Callable[[str], str] = input, out: Callable[[str], None] = print
) -> dict[str, Any]:
    m = manifest()
    agents = lib.known_agents()
    out(f"{m['name']}: which coding agent and model fills each agent slot?")
    out("Known agent CLIs (shared templates, agents/agents.json):")
    for i, a in enumerate(agents, 1):
        out(
            f"  {i}. {a['id']:<12} {a['name']:<18} {'installed' if lib.installed(a) else 'not found':<10} "
            f"{'tested with this framework' if a.get('tested') else 'UNTESTED template'}"
        )
    out(f"  {len(agents) + 1}. custom       your own command template ({{prompt}}, {{model}}, {{workspace}}, {{final}})")
    out("Suggestions from framework.json (a starting point; you decide):")
    for s in signature():
        sg = s.get("suggested") or {}
        by = "you run it" if s["launched_by"] == "user" else "launched by pjl/launch.py"
        out(f"  {s['id']:<13} {(sg.get('cli') or '-'):<12} {(sg.get('model') or '-'):<8} ({by})")

    def choose_cli(default: str | None) -> str:
        while True:
            r = ask(f"    agent [{'Enter = ' + default if default else 'number or id'}]: ").strip() or (default or "")
            if r.isdigit() and 1 <= int(r) <= len(agents):
                return str(agents[int(r) - 1]["id"])
            if (r.isdigit() and int(r) == len(agents) + 1) or r == "custom":
                name = ask("    name for your agent: ").strip() or "custom"
                t = ask("    its command template, one line: ").strip()
                if "{prompt}" in t:
                    cfg.setdefault("custom", {})[name] = {"template": t, "output": "text"}
                    if agent_for(name, cfg, lib):
                        return name
                    del cfg["custom"][name]
                    out("    the template cannot be split into words: is a quote left open?")
                    continue
                out("    the template must contain {prompt}")
                continue
            if agent_for(r, cfg, lib):
                return r
            out("    answer with a number or a known agent id")

    roles = [s for s in signature() if s["launched_by"] == "framework"]
    same = ask(f"Accept the suggestions for the {len(roles)} roles? [Y/n] ").strip().lower()
    for s in roles:
        sg = s.get("suggested") or {}
        if same not in ("n", "no") and sg.get("cli"):
            cfg.setdefault("slots", {})[s["id"]] = {"cli": sg["cli"], "model": sg.get("model")}
            continue
        out(f"  {s['label']}: {s['does']}")
        cli = choose_cli(sg.get("cli"))
        a = agent_for(cli, cfg, lib)
        hint = sg.get("model") if cli == sg.get("cli") else (a or {}).get("model_hint")
        while True:
            model = (
                ask(f"    model [{'Enter = ' + hint if hint else 'required' if lib.needs_model(a) else 'optional'}]: ").strip()
                or hint
            )
            if model or not lib.needs_model(a):
                break
        cfg.setdefault("slots", {})[s["id"]] = {"cli": cli, "model": model or None}
    for s in signature():
        if s["launched_by"] != "user":
            continue
        out(f"{s['label']}: {s['does']}")
        while True:
            cli = ask("    which agent is it (CLI or app id, e.g. claude-code; or 'human')? ").strip()
            if cli:
                break
        model = None
        if cli != "human":
            while not model:
                model = ask("    its model: ").strip()
        cfg.setdefault("slots", {})[s["id"]] = {"cli": cli, "model": model}
    return cfg


def summary(cfg: dict[str, Any]) -> str:
    return "\n".join(
        f"  {s['id']:<13} {cfg['slots'][s['id']]['cli']:<12} {cfg['slots'][s['id']].get('model') or '-'}"
        for s in signature()
        if s["id"] in cfg.get("slots", {})
    )


def role_agent(
    role: str, lib: ModuleType, agent: str | None = None, model: str | None = None, interactive: bool | None = None
) -> tuple[dict[str, Any], str | None]:
    """-> (agent dict, model) for a role: this launch's --agent/--model or $PJL_AGENT/$PJL_MODEL, else the saved choice;
    unset and on a terminal: ask now; unset without a terminal: NotConfigured."""
    cfg = load()
    agent = agent or os.environ.get("PJL_AGENT")
    model = model or os.environ.get("PJL_MODEL")
    if not agent:
        c = (cfg.get("slots") or {}).get(role)
        if not c:
            if interactive is None:
                interactive = sys.stdin.isatty() and sys.stdout.isatty()
            if not interactive:
                raise NotConfigured(
                    f"no agent chosen for the {role} slot. Run `python3 pjl/choose_agents.py` on a terminal, or "
                    f"non-interactively e.g. `python3 pjl/choose_agents.py --all <agent>:<model> --slot orchestrator=human`, "
                    f"or pass --agent/--model to this launch (known agents: python3 agents/agentlib.py list)"
                )
            cfg = ask_all(cfg, lib)
            save(cfg)
            c = cfg["slots"][role]
        agent, model = c["cli"], model or c.get("model")
    a = agent_for(agent, cfg, lib)
    if not a:
        if (cfg.get("custom") or {}).get(agent) is not None:
            raise NotConfigured(f"custom agent '{agent}' has an invalid template (must contain {{prompt}})")
        raise NotConfigured(f"unknown agent '{agent}' for {role} (known: {[x['id'] for x in lib.known_agents()]})")
    if lib.needs_model(a) and not model:
        raise NotConfigured(f"agent '{agent}' needs a model for {role}: run choose_agents.py or pass --model")
    return a, model


def hard_limit(role: str, pjl: Path) -> float | None:
    """-> the seconds after which launch.py or reader.py stops a role that still runs, or None: hard_limit_minutes of
    pjl/config.json (null: no limit), else HARD_LIMIT_FACTOR times the role's budget_minutes, which the role keeps itself and
    may exceed; no limit for a role without either."""
    try:
        cfg = json.loads((pjl / "config.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cfg = {}

    def minutes(key: str) -> tuple[bool, float | None]:
        """-> (whether key names the role, its positive number or None)"""
        d = cfg.get(key) if isinstance(cfg, dict) else None
        if not isinstance(d, dict) or role not in d:
            return False, None
        v = d[role]
        return True, v if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 else None

    given, limit = minutes("hard_limit_minutes")
    if not given:
        budget = minutes("budget_minutes")[1]
        limit = budget and budget * HARD_LIMIT_FACTOR
    return limit and limit * 60


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__.split("\n\n")[0],
        epilog=__doc__.split("\n\n", 1)[1],
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--accept-suggestions", action="store_true", help="use framework.json's suggestion for every role")
    ap.add_argument("--all", metavar="CLI:MODEL", help="the same agent and model for every role")
    ap.add_argument("--slot", action="append", default=[], metavar="SLOT=CLI[:MODEL]", help="one slot (repeatable)")
    ap.add_argument("--template", action="append", default=[], metavar="ID=TEMPLATE", help="define a custom agent")
    ap.add_argument("--show", action="store_true", help="print the saved choice and exit")
    a = ap.parse_args(argv)
    lib = shared()
    cfg = load()
    if a.show:
        print(summary(cfg) or "nothing chosen yet")
        probs = check(cfg, lib)
        print("\n".join(probs))
        return 2 if probs else 0
    for t in a.template:
        name, sep, tpl = t.partition("=")
        name = name.strip()
        if not sep or not name or not tpl.strip():
            print(f"choose_agents.py: --template {t!r}: expected ID=TEMPLATE with a nonempty name and template", file=sys.stderr)
            return 2
        if "{prompt}" not in tpl:
            print(f"choose_agents.py: --template {name}: the template must contain {{prompt}}", file=sys.stderr)
            return 2
        cfg.setdefault("custom", {})[name] = {"template": tpl, "output": "text"}
    specs = (
        [x for x in os.environ.get("PJL_AGENTS", "").split(",") if x.strip()]
        if not (a.all or a.slot or a.accept_suggestions)
        else []
    )
    if a.accept_suggestions:
        for s in signature():
            if s["launched_by"] == "framework" and s.get("suggested"):
                cfg.setdefault("slots", {})[s["id"]] = dict(s["suggested"])
    specs += ([f"all={a.all}"] if a.all else []) + a.slot
    parse_specs(specs, cfg)
    if not (specs or a.accept_suggestions):
        if not (sys.stdin.isatty() and sys.stdout.isatty()):
            print("choose_agents.py: no terminal to ask on; use the flags or $PJL_AGENTS (see --help)", file=sys.stderr)
            return 2
        cfg = ask_all(cfg, lib)
    probs = check(cfg, lib)
    if probs:
        print("choose_agents.py: not saved:\n  " + "\n  ".join(probs), file=sys.stderr)
        return 2
    save(cfg)
    print(f"saved {CONFIG.relative_to(WS)}:\n{summary(cfg)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
