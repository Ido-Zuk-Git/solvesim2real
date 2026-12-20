"""Interleave fresh processes and retain each wall time, peak RSS and trajectory hash."""

import json
import os
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "sim/tools")
import execution

E = Path(__file__).parent
F = E.parents[1]
R = F / "runs/extra-revision-1"
H = F / "runs/review/final"
C = Path("pjl/cases/door-R01")
PY = "sim/env-5ce6643f3092/bin/python"
ROOT = R / "cost"
TASKS = "Door0 Door1 Door2 bare hand iiwa joint mobile other pair panda sawyer varied".split()
EXPORTS = {"A": "base", "B": "revised", "C": "rejected"}


def read(path):
    return json.loads(path.read_text())


def benchmark(task, side, out):
    marker = R / EXPORTS[side] / "run.json"
    export = Path(read(marker)["export"])
    export.relative_to(Path.cwd())
    code = {
        "joint": H / "joint.py",
        "panda": H / "probe.py",
        "iiwa": H / "probe.py",
    }.get(task, F / "evidence/spread.py")
    env = dict(execution.environment(), PYTHONPATH=str(export), CAP="6G")
    with execution.take_slot("extra revision cost"):
        start = time.monotonic()
        process = execution.capped([PY, "-B", str(code), task], env=env, capture_output=True)
        elapsed = time.monotonic() - start
        usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    print(process.stderr, process.stdout, sep="\n")
    process.check_returncode()
    result = json.loads(process.stdout.splitlines()[-1])
    result.update(wall_s=elapsed, peak_rss_mb=usage.ru_maxrss / 1024,
                  cpu_s=usage.ru_utime + usage.ru_stime, export=os.fspath(export))
    out.write_text(json.dumps(result, indent=2) + "\n")


def run(pairs, tasks, root=ROOT, sides="AB"):
    for index in range(pairs):
        for task in tasks:
            for side in (sides if index % 2 == 0 else sides[::-1]):
                out = root / f"{task}_{index:02d}{side}"
                result = out / "run.json"
                if result.is_file():
                    continue
                out.mkdir(parents=True, exist_ok=True)
                command = ["python3", "-B"]
                if task.startswith("Door"):
                    command += ["sim/tools/run.py", "--no-log", "--base", str(C / "base.diff"),
                                "--seed", task[-1], "--out", str(out)]
                    if side == "B":
                        command += ["--diff", str(F / "fix.diff")]
                    elif side == "C":
                        command += ["--diff", str(R / "rejected.diff")]
                else:
                    command += [__file__, "child", task, side, str(result)]
                with (out / "process.log").open("a") as log:
                    print(" ".join(command), file=log, flush=True)
                    for attempt in range(12):
                        process = subprocess.run(command, stdout=log, stderr=subprocess.STDOUT)
                        if process.returncode != 6 or attempt == 11:
                            process.check_returncode()
                            break
                        print(f"{out.name} waiting for PJL's memory threshold", flush=True)
                        time.sleep(10)
                row = read(result)
                ref = read(R / EXPORTS[side] / "run.json")
                assert row["export"] == ref["export"]
                print(out.name, round(row["wall_s"], 3), round(row["peak_rss_mb"], 2), row["state_hash"], flush=True)


def report(root=ROOT, left="A"):
    first = "Pinned" if left == "A" else "Rejected"
    print(f"Task | Pairs | {first} and revised wall medians [range] in s | Change | Drop-one-pair range | "
          f"{first} and revised RSS medians [range] in MiB | Change | Same integration state")
    print("|".join(["---"] * 8))
    values = []
    for task in TASKS:
        pairs = []
        for side_a in sorted(root.glob(f"{task}_*{left}/run.json")):
            side_b = side_a.parent.with_name(side_a.parent.name[:-1] + "B") / "run.json"
            if side_b.exists():
                pairs.append((read(side_a), read(side_b)))
        if not pairs:
            continue
        a, b = zip(*pairs)
        for side in a, b:
            assert len({row["state_hash"] for row in side}) == 1
        aw, bw = ([r["wall_s"] for r in side] for side in (a, b))
        ar, br = ([r["peak_rss_mb"] for r in side] for side in (a, b))
        describe = lambda v: f"{statistics.median(v):.3f} [{min(v):.3f}, {max(v):.3f}]"
        change = lambda x, y: 100 * (statistics.median(y) / statistics.median(x) - 1)
        sensitivity = [change(aw[:i] + aw[i+1:], bw[:i] + bw[i+1:]) for i in range(len(pairs))] if len(pairs) > 1 else []
        spread = f"{min(sensitivity):+.2f}% to {max(sensitivity):+.2f}%" if sensitivity else "—"
        print(f"{task} | {len(pairs)} | {describe(aw)} → {describe(bw)} | {change(aw,bw):+.2f}% | {spread} | "
              f"{describe(ar)} → {describe(br)} | {change(ar,br):+.2f}% | {a[0]['state_hash']==b[0]['state_hash']}")
        for index, (before, after) in enumerate(pairs):
            values.append((task, index, before, after))
    print(f"\n{first} and revised values for each pair. Wall time in s and peak RSS in MiB.")
    print(f"\nTask | Pair | {left} wall | B wall | {left} RSS | B RSS | {left} state hash prefix | B state hash prefix")
    print("|".join(["---"] * 8))
    for task, index, a, b in values:
        print(f"{task} | {index} | {a['wall_s']:.3f} | {b['wall_s']:.3f} | "
              f"{a['peak_rss_mb']:.2f} | {b['peak_rss_mb']:.2f} | {a['state_hash'][:16]} | {b['state_hash'][:16]}")


if sys.argv[1] == "child":
    try:
        benchmark(sys.argv[2], sys.argv[3], Path(sys.argv[4]))
    except execution.common.LoopError as error:
        print(error, file=sys.stderr)
        sys.exit(error.code)
elif sys.argv[1] == "report":
    report()
elif sys.argv[1] == "incremental-report":
    report(R / "incremental", "C")
elif sys.argv[1] == "incremental":
    run(int(sys.argv[2]), sys.argv[3:], R / "incremental", "CB")
else:
    run(int(sys.argv[1]), sys.argv[2:] or TASKS)
