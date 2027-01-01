"""sweep.py EXPORT_WITHOUT EXPORT_WITH PY OUT.md RUNDIR: every environment with and without the fix; are the trajectories the same?"""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

e0, e1, py, md, rd = sys.argv[1:]
one = ["Lift", "Stack", "NutAssembly", "NutAssemblySquare", "NutAssemblyRound", "PickPlace", "PickPlaceCan", "PickPlaceMilk",
       "PickPlaceBread", "PickPlaceCereal", "PickPlaceSingle", "Door", "ToolHang"]
two = ["TwoArmLift", "TwoArmPegInHole", "TwoArmHandover", "TwoArmTransport"]
jobs = [(e, r, "random") for e in one for r in ("Panda", "Sawyer")]
jobs += [(e, r, "random") for e in two for r in ("Panda,Panda", "Sawyer,Sawyer")]
jobs += [("Lift", "Panda", "lift_pad"), ("Wipe", "Panda", "override")]
jobs += [("Wipe", r, "press") for r in ("Panda", "Sawyer", "IIWA", "UR5e", "Kinova3", "Jaco")]


def roll(job, side):
    env, rob, mode = job
    out = Path(rd) / f"{env}_{rob}_{mode}_{side}".replace(",", "+")
    c = [str(Path(__file__).with_name("side.sh")), e0, e1, side, py, "--env", env, "--robots", rob, "--mode", mode, "--out", str(out)]
    q = subprocess.run(c, capture_output=True, text=True)
    if q.returncode:
        return {"err": (q.stderr.strip().splitlines() or ["?"])[-1][:120]}
    return json.loads((out / "run.json").read_text())


def compare(job):
    env, rob, mode = job
    a, b = roll(job, "without"), roll(job, "with")
    if "err" in a or "err" in b:
        return f"| {env} | {rob} | {mode} | did not run: {a.get('err')} / {b.get('err')} | | | | |"
    same = "yes" if a["state_hash"] == b["state_hash"] else "NO"
    return (f"| {env} | {rob} | {mode} | {same} | {a['pad_table_contact_mu']} | {b['pad_table_contact_mu']} "
            f"| {a['table_mu']} | {b['table_mu']} |")


rows = ["# Every environment without and with the fix (scripts/sweep.py)", "",
        "| environment | robots | actions | same trajectory | pad/table friction without | with | table friction without | with |",
        "|---|---|---|---|---|---|---|---|"]
with ThreadPoolExecutor(5) as pool:  # five rollouts at once; the result of a rollout does not depend on the others
    for row in pool.map(compare, jobs):
        rows.append(row)
        print(row, flush=True)
Path(md).write_text("\n".join(rows) + "\n")
