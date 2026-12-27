#!/usr/bin/env python3
"""Compare the mass of robosuite's task objects with sourced real-world ranges (refs.json).

    python tools/realism/realism.py <robosuite checkout> [--seeds N] [--json out.json]

Needs robosuite's own dependencies (mujoco below 3.10).  It builds each environment with the Panda arm, resets it
with seeds 0..N-1 and reads the compiled model.  A flag is a lead to check, not a finding: it does not say that any
episode result would change.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENVS = ("Lift Stack NutAssembly PickPlace Door Wipe ToolHang TwoArmLift TwoArmPegInHole TwoArmTransport "
        "TwoArmHandover").split()
ROBOT = ("robot", "gripper", "mount", "mobilebase", "fixed_", "left_", "right_", "controller")
FACTOR = 1.5  # how far outside the range a mass is before it is flagged


def compare(low: float, high: float, real: list | None) -> tuple[str, float | None]:
    """Simulated masses low..high against the real range: (light | heavy | close | unchecked, factor)."""
    if not real:
        return "unchecked", None
    if high * FACTOR <= real[0]:
        return "light", round(real[0] / high, 1)
    if low >= real[1] * FACTOR:
        return "heavy", round(low / real[1], 1)
    return "close", None


def dump(repo: str, env_name: str, seeds: int) -> dict:
    """Runs in a process of its own: the objects of one environment, over its seeds."""
    sys.path.insert(0, repo)
    try:
        import pynput.keyboard  # noqa: F401  (needs a display; only the keyboard teleoperation uses it)
    except Exception:
        from unittest.mock import MagicMock
        for name in ("pynput", "pynput.keyboard", "hid"):
            sys.modules[name] = MagicMock()
    import mujoco
    import numpy as np
    import robosuite

    two = env_name.startswith("TwoArm")
    rows: dict = {}
    pads: list = []
    for seed in range(seeds):
        env = robosuite.make(env_name, robots=["Panda", "Panda"] if two else "Panda", has_renderer=False,
                             has_offscreen_renderer=False, use_camera_obs=False, seed=seed)
        env.reset()
        m, d = env.sim.model._model, env.sim.data._data

        def name(kind, i):
            return mujoco.mj_id2name(m, kind, i) or ""

        for b in range(1, m.nbody):
            n, parent = name(mujoco.mjtObj.mjOBJ_BODY, b), name(mujoco.mjtObj.mjOBJ_BODY, m.body_parentid[b])
            top = m.body_parentid[b] == 0 and not n.startswith(ROBOT)
            held = any(k in n for k in ("peg", "hole")) and not any(k in parent for k in ("peg", "hole"))
            if not (top or held) or n.startswith(ROBOT[:3]):
                continue
            tree = [b]
            for c in range(b + 1, m.nbody):
                if m.body_parentid[c] in tree:
                    tree.append(c)
            geoms = [g for g in range(m.ngeom) if m.geom_bodyid[g] in tree and (m.geom_contype[g] or m.geom_conaffinity[g])]
            if not geoms:
                continue
            frame = d.xmat[b].reshape(3, 3)
            low, high = np.full(3, np.inf), np.full(3, -np.inf)
            for g in geoms:
                rot, box = d.geom_xmat[g].reshape(3, 3), m.geom_aabb[g]
                centre = frame.T @ (d.geom_xpos[g] + rot @ box[:3] - d.xpos[b])
                half = np.abs(frame.T @ rot) @ box[3:]
                low, high = np.minimum(low, centre - half), np.maximum(high, centre + half)
            row = rows.setdefault(n, {"env": env_name, "body": n, "mass_g": [], "size_cm": None, "friction": 0.0})
            row["mass_g"].append(round(float(m.body_subtreemass[b]) * 1000, 1))
            row["size_cm"] = row["size_cm"] or [round(float(x) * 100, 1) for x in sorted(high - low, reverse=True)]
            row["friction"] = max([row["friction"]] + [round(float(m.geom_friction[g][0]), 2) for g in geoms])
        if seed == 0:
            pads = [float(m.geom_friction[g][0]) for g in range(m.ngeom)
                    if "pad" in name(mujoco.mjtObj.mjOBJ_GEOM, g) and m.geom_contype[g]]
        env.close()
    return {"rows": list(rows.values()), "pad_friction": max(pads, default=None)}


def report(dumps: list, refs: dict) -> list:
    out = []
    for d in dumps:
        for row in d["rows"]:
            if row["body"] in refs["ignore"]:
                continue
            ref = refs["objects"].get(row["body"], {"name": row["body"], "real": None, "basis": "No reference yet."})
            low, high = min(row["mass_g"]), max(row["mass_g"])
            flag, factor = compare(low, high, ref["real"])
            out.append({**ref, "body": row["body"], "env": row["env"], "size_cm": row["size_cm"], "sim_g": [low, high],
                        "flag": flag, "factor": factor, "friction": row["friction"], "pad_friction": d["pad_friction"]})
    return sorted(out, key=lambda o: (o["flag"] not in ("light", "heavy"), bool(o.get("on_purpose")), -(o["factor"] or 0)))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repo", help="a robosuite checkout")
    ap.add_argument("--seeds", type=int, default=8)
    ap.add_argument("--json", help="also write the rows, with their sources, to this file")
    ap.add_argument("--env", help=argparse.SUPPRESS)
    a = ap.parse_args()
    repo = str(Path(a.repo).resolve())
    if a.env:
        print("JSON" + json.dumps(dump(repo, a.env, a.seeds)))
        return

    def run(env_name):
        p = subprocess.run([sys.executable, __file__, repo, "--env", env_name, "--seeds", str(a.seeds)],
                           capture_output=True, text=True, timeout=900)
        lines = [line for line in p.stdout.splitlines() if line.startswith("JSON")]
        if not lines:
            sys.exit(f"{env_name} failed:\n{p.stderr[-2000:]}")
        return json.loads(lines[-1][4:])

    with ThreadPoolExecutor(4) as pool:
        dumps = list(pool.map(run, ENVS))
    refs = json.loads((HERE / "refs.json").read_text(encoding="utf-8"))
    rows = report(dumps, refs)
    print(f"{'flag':<10}{'object':<42}{'simulated g':<18}{'real g':<14}note")
    for o in rows:
        sim = f"{o['sim_g'][0]:g}" if o["sim_g"][0] == o["sim_g"][1] else f"{o['sim_g'][0]:g}-{o['sim_g'][1]:g}"
        real = "-".join(f"{x:g}" for x in o["real"]) if o["real"] else "?"
        note = [f"{o['factor']:g}x" if o["factor"] else "", "if full" if o.get("if") == "full" else "",
                "probably on purpose" if o.get("on_purpose") else ""]
        print(f"{o['flag']:<10}{o['name'][:40]:<42}{sim:<18}{real:<14}{', '.join(x for x in note if x)}")
    if a.json:
        Path(a.json).write_text(json.dumps({"objects": rows, "sources": refs["sources"]}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
