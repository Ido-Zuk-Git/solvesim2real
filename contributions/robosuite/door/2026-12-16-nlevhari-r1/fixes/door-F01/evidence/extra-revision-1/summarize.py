"""Compare the resumption replay, mass controls and fixed Door logs against the saved rejection."""

import json
import sys
from pathlib import Path

import numpy as np

F = Path("pjl/fixes/door-F01")
R = F / "runs/extra-revision-1"
H = F / "runs/review/final"


def read(path):
    return json.loads(path.read_text())


def transitions():
    before = read(R / "rejected.pause.json")
    assert before == dict(read(H / "B.pause.json"), side="rejected")
    checks = dict(rejected=before)
    for mode in ("pause", "continuous"):
        revised = read(R / f"revised.{mode}.json")
        checks[mode] = revised
        assert revised["inputs"] == before["inputs"] and not revised["warnings"]
        assert all(speed < limit for speed, limit in zip(revised["speed_at_or_before"], [2.175] * 4 + [2.61] * 3))
        assert revised["position_margin"] > 0
        with np.load(R / f"rejected.{mode}.npz") as a, np.load(R / f"revised.{mode}.npz") as b:
            prefix = slice(None, 350 if mode == "pause" else None)
            for key in a.files:
                np.testing.assert_array_equal(a[key][prefix], b[key][prefix])
            max_rate = float(np.abs(np.diff(b["E"], axis=0)).max() / .002)
            assert max_rate < 1000
            print(mode, "maximum applied rate", max_rate, "J2 at re-enable", revised["rate"])
        if mode == "pause":
            assert revised["lower"] > revised["upper"] and abs(revised["rate_limited_motor"]) < revised["rated_motor"]
            e_at_resume = revised["sequence"][3][-1]
            np.testing.assert_allclose(e_at_resume, revised["lower"], atol=1e-11, rtol=0)
            assert revised["sequence"][4][-1] < 87
            print("J2 samples [step, time, enabled, motor, gravity, command]", revised["sequence"])
    print("All recorded arm samples match through the hold and throughout the continuous control.")
    current = R / "current.pause.json"
    if current.exists():
        assert read(current) == dict(checks["pause"], side="current")
        checks["current"] = read(current)
        print("The cumulative export reproduces the revised pause measurements.")
    startup = {}
    historical = read(F / "evidence/transitions.json")["fixed0"]
    for name in ("plain", "resume", "mass", "mass_const", "mass_live"):
        row = read(R / f"revised.{name}.json")
        startup[name] = row
        assert row["state_hash"] == historical[name]["state_hash"]
        assert row["actions"] == historical[name]["actions"]
        assert not row["over_limit"] and not row["warnings"] and row["rate"] < 1000
        first = max(map(abs, row["start_e"]))
        assert first < 1e-10 and row["gravity_sum_error"] < 1e-10
        print(name, "initial", first, "max rate", row["rate"], "gravity residual", row["gravity_sum_error"])
    assert startup["mass"]["body_mass"] == startup["mass_const"]["body_mass"] != startup["plain"]["body_mass"]
    inertia = read(R / "revised.inertia.json")
    assert inertia == historical["inertia"] and not inertia["invalid"] and inertia["worst_possible"] > 0
    priorities = read(R / "priority.json")
    for row in priorities:
        print("sign", row["sign"], "resume", row["resume"], "motor capacity conflict", row["motor_capacity_conflict"])
    checks.update(mass_and_return_checks=startup, inertia=inertia, priority=priorities)
    return checks


def door():
    old = read(F / "evidence/metrics.json")
    new = read(R / "metrics.json")
    runs = {}
    for name in ("revised", "fixed1", "fixed2", "current"):
        previous = "fixed0" if name == "revised" else name
        old_run = read(F / "runs" / previous / "run.json")
        new_run = read(R / name / "run.json")
        assert old_run["state_hash"] == new_run["state_hash"]
        assert new[name] == old[previous], [key for key in new[name] if new[name][key] != old[previous][key]]
        print(name, new_run["state_hash"], "peak J5", new[name]["peak_abs_U"][4],
              "peak rate", max(new[name]["max_rate"]), "frozen air J5", new[name]["fixed"]["air5"],
              "final hinge", new_run["scene_metrics"]["hinge_angle_rad"])
        runs[name] = dict(state_hash=new_run["state_hash"], scene_metrics=new_run["scene_metrics"])
    return runs


checks = transitions()
if (R / "metrics.json").exists():
    checks["door"] = door()
Path(sys.argv[1]).write_text(json.dumps(checks, indent=2) + "\n")
