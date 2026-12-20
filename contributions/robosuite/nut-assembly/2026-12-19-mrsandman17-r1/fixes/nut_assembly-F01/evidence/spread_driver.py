"""Interleaved without/with-fix runs of spread.py over a spread of robosuite environments.
Usage: python3 spread_driver.py OUTDIR REPS
Each run is a separate process (pjl/capped.sh $PY spread.py ...), wall time measured around the process,
peak RSS from /usr/bin/time -l (macOS, bytes). Order per config and rep: without, with."""
import json, os, re, subprocess, sys, time
W = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../../.."))
PY = subprocess.check_output(["python3", "sim/tools/run.py", "--python"], cwd=W, text=True).strip()
SIDES = {"without": W + "/sim/exports/robosuite-5ce6643f3092-pinned-nodiff",
         "with": json.load(open(W + "/pjl/fixes/nut_assembly-F01/runs/fixed/run.json"))["export"]}
CONFIGS = [("Lift", "Panda"), ("Stack", "Panda"), ("Door", "Panda"), ("PickPlaceCan", "Panda"),
           ("NutAssemblySquare", "Panda"), ("ToolHang", "Panda"), ("Wipe", "Panda"),
           ("TwoArmLift", "Panda,Panda"), ("TwoArmHandover", "Panda,Panda"),
           ("Lift", "PandaOmron"), ("Lift", "PandaDexRH"),
           ("Lift", "Sawyer"), ("Lift", "UR5e"), ("Door", "IIWA"), ("TwoArmLift", "Sawyer,Sawyer")]
out, reps = sys.argv[1], int(sys.argv[2])
os.makedirs(out, exist_ok=True)
rows = []
for rep in range(reps):
    for env, rob in CONFIGS:
        for side, exp in SIDES.items():
            f = f"{out}/{env}_{rob.replace(',', '-')}_{side}_r{rep}.json"
            cmd = ["/usr/bin/time", "-l", W + "/pjl/capped.sh", PY, W + "/pjl/fixes/nut_assembly-F01/evidence/spread.py", env, rob, f]
            t0 = time.perf_counter()
            p = subprocess.run(cmd, cwd=out, env=dict(os.environ, PYTHONPATH=exp), capture_output=True, text=True)
            wall = time.perf_counter() - t0
            m = re.search(r"(\d+)\s+maximum resident set size", p.stderr)
            row = {"env": env, "robots": rob, "side": side, "rep": rep, "rc": p.returncode, "wall_s": round(wall, 3),
                   "peak_rss_mb": round(int(m.group(1)) / 2**20, 1) if m else None}
            if p.returncode == 0:
                r = json.load(open(f)); row.update({k: r[k] for k in ("zero", "random", "script_wall_s")})
            else:
                row["stderr_tail"] = p.stderr[-800:]
            rows.append(row); print(json.dumps({k: row[k] for k in ("env", "robots", "side", "rep", "rc", "wall_s", "peak_rss_mb")}), flush=True)
json.dump(rows, open(f"{out}/rows.json", "w"), indent=1)
