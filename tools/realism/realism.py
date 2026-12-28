#!/usr/bin/env python3
"""Compare the mass of robosuite's task objects with sourced real-world ranges (refs.json).

    python tools/realism/realism.py <robosuite checkout> [--seeds N] [--json out.json]

Needs robosuite's own dependencies (mujoco below 3.10).  It builds each environment with the Panda arm, resets it
with seeds 0..N-1 and reads the compiled model.  A flag is a lead to check, not a finding: it does not say that any
episode result would change.
"""

from __future__ import annotations

import argparse
import importlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ENVS = ["Lift", "Stack", "NutAssembly", "PickPlace", "Door", "Wipe", "ToolHang", "TwoArmLift", "TwoArmPegInHole"]
ENVS += ["TwoArmTransport", "TwoArmHandover"]
ROBOT = ("robot", "gripper", "mount", "mobilebase", "fixed_", "left_", "right_", "controller")
FACTOR = 1.5  # how far outside the range a mass is before it is flagged

Row = dict[str, Any]
Sim = Any  # mujoco's and robosuite's objects: neither package is installed where the types are checked


def compare(low: float, high: float, real: list[float] | None) -> tuple[str, float | None]:
    """Simulated masses low..high against the real range -> (light | heavy | close | unchecked, factor)."""
    if not real:
        return "unchecked", None
    if high * FACTOR <= real[0]:
        return "light", round(real[0] / high, 1)
    if low >= real[1] * FACTOR:
        return "heavy", round(low / real[1], 1)
    return "close", None


def times(rotation: Sim, vector: Sim) -> list[float]:
    """A row-major 3x3 matrix (nine numbers) times a vector."""
    return [sum(float(rotation[3 * i + j]) * float(vector[j]) for j in range(3)) for i in range(3)]


def extent(m: Sim, d: Sim, body: int, geoms: list[int]) -> list[float]:
    """The sides, in cm and longest first, of the box around these geoms, along the body's own axes."""
    frame = [float(d.xmat[body][3 * j + i]) for i in range(3) for j in range(3)]  # the transpose: world -> body
    low, high = [float("inf")] * 3, [float("-inf")] * 3
    for g in geoms:
        rotation, box = d.geom_xmat[g], m.geom_aabb[g]
        offset = times(rotation, box[:3])
        centre = times(frame, [float(d.geom_xpos[g][i]) + offset[i] - float(d.xpos[body][i]) for i in range(3)])
        turned = [sum(frame[3 * i + k] * float(rotation[3 * k + j]) for k in range(3)) for i in range(3) for j in range(3)]
        half = [sum(abs(turned[3 * i + j]) * float(box[3 + j]) for j in range(3)) for i in range(3)]
        low = [min(low[i], centre[i] - half[i]) for i in range(3)]
        high = [max(high[i], centre[i] + half[i]) for i in range(3)]
    return [round((high[i] - low[i]) * 100, 1) for i in (0, 1, 2)]


def objects(mujoco: Sim, m: Sim) -> list[tuple[str, int, list[int]]]:
    """The task's objects in a model -> (name, body, its colliding geoms): top-level bodies, and a peg or hole on an arm."""

    def name(body: int) -> str:
        return mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, body) or ""

    found = []
    for body in range(1, m.nbody):
        own, parent = name(body), name(m.body_parentid[body])
        top = m.body_parentid[body] == 0 and not own.startswith(ROBOT)
        held = any(k in own for k in ("peg", "hole")) and not any(k in parent for k in ("peg", "hole"))
        if not (top or held) or own.startswith(ROBOT[:3]):
            continue
        tree = [body]
        for child in range(body + 1, m.nbody):  # a parent comes before its children, so one pass finds them all
            if m.body_parentid[child] in tree:
                tree.append(child)
        geoms = [g for g in range(m.ngeom) if m.geom_bodyid[g] in tree and (m.geom_contype[g] or m.geom_conaffinity[g])]
        if geoms:
            found.append((own, body, geoms))
    return found


def dump(repo: str, env_name: str, seeds: int) -> Row:
    """Runs in a process of its own: the objects of one environment, over its seeds."""
    sys.path.insert(0, repo)
    try:
        importlib.import_module("pynput.keyboard")  # needs a display; only the keyboard teleoperation uses it
    except ImportError:
        from unittest.mock import MagicMock

        sys.modules.update({name: MagicMock() for name in ("pynput", "pynput.keyboard", "hid")})
    mujoco = importlib.import_module("mujoco")
    robosuite = importlib.import_module("robosuite")

    robots = ["Panda", "Panda"] if env_name.startswith("TwoArm") else "Panda"
    rows: dict[str, Row] = {}
    pads: list[float] = []
    for seed in range(seeds):
        env = robosuite.make(
            env_name, robots=robots, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=seed
        )
        env.reset()
        m = env.sim.model._model  # noqa: SLF001 (mujoco's own model, which robosuite wraps)
        d = env.sim.data._data  # noqa: SLF001
        for name, body, geoms in objects(mujoco, m):
            row = rows.setdefault(name, {"env": env_name, "body": name, "mass_g": [], "size_cm": None, "friction": 0.0})
            row["mass_g"].append(round(float(m.body_subtreemass[body]) * 1000, 1))
            row["size_cm"] = row["size_cm"] or sorted(extent(m, d, body, geoms), reverse=True)
            row["friction"] = max([row["friction"]] + [round(float(m.geom_friction[g][0]), 2) for g in geoms])
        if seed == 0:
            pads = [
                float(m.geom_friction[g][0])
                for g in range(m.ngeom)
                if m.geom_contype[g] and "pad" in (mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_GEOM, g) or "")
            ]
        env.close()
    return {"rows": list(rows.values()), "pad_friction": max(pads, default=None)}


def report(dumps: list[Row], refs: Row) -> list[Row]:
    """The environments' objects against refs.json -> one row per object, the flagged ones first."""
    out = []
    for d in dumps:
        for row in d["rows"]:
            if row["body"] in refs["ignore"]:
                continue
            ref = refs["objects"].get(row["body"], {"name": row["body"], "real": None, "basis": "No reference yet."})
            low, high = min(row["mass_g"]), max(row["mass_g"])
            flag, factor = compare(low, high, ref["real"])
            out.append(
                {
                    **ref,
                    "body": row["body"],
                    "env": row["env"],
                    "size_cm": row["size_cm"],
                    "sim_g": [low, high],
                    "flag": flag,
                    "factor": factor,
                    "friction": row["friction"],
                    "pad_friction": d["pad_friction"],
                }
            )
    return sorted(
        out, key=lambda o: (o["flag"] not in ("light", "heavy"), bool(o.get("on_purpose")), -(o["factor"] or 0), o["name"])
    )


def table(rows: list[Row]) -> str:
    """The report as text."""
    lines = [f"{'flag':<10}{'object':<42}{'simulated g':<18}{'real g':<14}note"]
    for o in rows:
        low, high = o["sim_g"]
        sim = f"{low:g}" if low == high else f"{low:g}-{high:g}"
        real = "-".join(f"{x:g}" for x in o["real"]) if o["real"] else "?"
        notes = [
            f"{o['factor']:g}x" if o["factor"] else "",
            "if full" if o.get("if") == "full" else "",
            "probably on purpose" if o.get("on_purpose") else "",
        ]
        lines.append(f"{o['flag']:<10}{o['name'][:40]:<42}{sim:<18}{real:<14}{', '.join(x for x in notes if x)}")
    return "\n".join(lines)


def run_env(repo: str, env_name: str, seeds: int) -> Row:
    """dump() in a fresh Python: robosuite keeps state between environments."""
    command = [sys.executable, str(HERE / "realism.py"), repo, "--env", env_name, "--seeds", str(seeds)]
    p = subprocess.run(command, capture_output=True, text=True, timeout=900, check=False)
    lines = [line for line in p.stdout.splitlines() if line.startswith("JSON")]
    if not lines:
        sys.exit(f"{env_name} failed:\n{p.stderr[-2000:]}")
    result: Row = json.loads(lines[-1][4:])
    return result


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Flag robosuite objects with unrealistic masses.")
    ap.add_argument("repo", help="a robosuite checkout")
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--json", help="also write the rows, with their sources, to this file")
    ap.add_argument("--env", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    repo = str(Path(a.repo).resolve())
    if a.env:
        print("JSON" + json.dumps(dump(repo, a.env, a.seeds)))
        return
    with ThreadPoolExecutor(4) as pool:
        dumps = list(pool.map(lambda env_name: run_env(repo, env_name, a.seeds), ENVS))
    refs = json.loads((HERE / "refs.json").read_text(encoding="utf-8"))
    rows = report(dumps, refs)
    print(table(rows))
    if a.json:
        Path(a.json).write_text(json.dumps({"objects": rows, "sources": refs["sources"]}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
