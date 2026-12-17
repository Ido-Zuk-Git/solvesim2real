"""Interleaved, repeated runs of envs.py without and with the fix.

Usage: python3 driver.py EXPORT_WITHOUT EXPORT_WITH OUT.jsonl REPEATS STEPS CONFIG [CONFIG ...]
CONFIG = ENV:ROBOT:CONTROLLER:SEED. For each repeat and each config: without, then with (order alternates
every repeat: without/with, with/without, ...). Each run is a fresh process (PYTHONPATH = the export).
Run the driver itself under pjl/capped.sh while holding the PJL slot.
"""
import json
import os
import subprocess
import sys

PY = "<workspace>/sim/env-5ce6643f3092/bin/python"
HERE = os.path.dirname(os.path.abspath(__file__))


def run(export, cfg, steps):
    env, robot, ctrl, seed = cfg.split(":")
    e = dict(os.environ, PYTHONPATH=export, MUJOCO_GL="egl", PYTHONDONTWRITEBYTECODE="1")
    p = subprocess.run([PY, "-u", os.path.join(HERE, "envs.py"), env, robot, ctrl, seed, str(steps)],
                       env=e, capture_output=True, text=True, cwd="<tmp>")
    lines = [ln for ln in p.stdout.splitlines() if ln.startswith("{")]
    if p.returncode or not lines:
        return {"env": env, "robots": robot, "controller": ctrl, "seed": int(seed), "error": p.stderr[-800:]}
    return json.loads(lines[-1])


def main():
    without, with_, out, reps, steps, cfgs = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), sys.argv[6:]
    with open(out, "a") as f:
        for r in range(reps):
            for cfg in cfgs:
                order = [("without", without), ("with", with_)]
                if r % 2:
                    order.reverse()
                for side, exp in order:
                    res = run(exp, cfg, steps)
                    res.update(side=side, rep=r, cfg=cfg)
                    f.write(json.dumps(res) + "\n")
                    f.flush()
                    print(side, cfg, res.get("wall_s"), res.get("state_hash", "")[:12], res.get("error", "")[-200:], flush=True)


if __name__ == "__main__":
    main()
