"""Survey every robosuite robot arm model and gripper model for (a) the compiled joint armature and
(b) physically impossible body inertials: radius of gyration k = sqrt(I_max / m) larger than r, the
largest distance from the body's centre of mass to any point of its own geoms (bounding spheres,
visual and collision). Every mass element lies within r, so k <= r is required.

Usage (robosuite imported from the export or tree on PYTHONPATH):
    $PY survey_models.py OUT.json
"""
import json
import sys

import numpy as np

from robosuite.models.grippers import GRIPPER_MAPPING
from robosuite.models.robots.robot_model import REGISTERED_ROBOTS


def compile_model(xml_model):
    return xml_model.get_model(mode="mujoco")


def body_report(m):
    rows = []
    for b in range(1, m.nbody):
        mass = float(m.body_mass[b])
        if mass <= 0:
            continue
        name = m.body(b).name
        inert = np.array(m.body_inertia[b])
        ipos = np.array(m.body_ipos[b])
        k = float(np.sqrt(inert.max() / mass))
        geoms = [g for g in range(m.ngeom) if m.geom_bodyid[g] == b]
        if geoms:
            r = max(float(np.linalg.norm(m.geom_pos[g] - ipos) + m.geom_rbound[g]) for g in geoms)
        else:
            r = None
        # MuJoCo fluid "inertia model" equivalent box half-sizes
        I1, I2, I3 = inert
        half = [np.sqrt(max(0.0, 3 / (2 * mass) * (a + b_ - c))) for a, b_, c in ((I2, I3, I1), (I1, I3, I2), (I1, I2, I3))]
        rows.append(
            dict(
                body=name,
                mass=mass,
                inertia=inert.tolist(),
                k=k,
                r=r,
                k_over_r=(k / r) if r else None,
                equiv_box_side_max=2 * float(max(half)),
            )
        )
    return rows


def main(out):
    res = {"robots": {}, "grippers": {}}
    for name, cls in sorted(REGISTERED_ROBOTS.items()):
        try:
            model = cls()
            m = compile_model(model)
        except Exception as e:  # some robots need optional assets
            res["robots"][name] = {"error": repr(e)}
            continue
        hinge = [j for j in range(m.njnt) if m.jnt_type[j] in (2, 3)]
        arm = [float(m.dof_armature[m.jnt_dofadr[j]]) for j in hinge]
        bodies = body_report(m)
        res["robots"][name] = {
            "xml": model.file,
            "armature": arm,
            "bodies": bodies,
            "impossible": [b["body"] for b in bodies if b["k_over_r"] and b["k_over_r"] > 1.0],
        }
    for name, cls in sorted((k, v) for k, v in GRIPPER_MAPPING.items() if k is not None and v is not None):
        try:
            model = cls()
            m = compile_model(model)
        except Exception as e:
            res["grippers"][name] = {"error": repr(e)}
            continue
        bodies = body_report(m)
        res["grippers"][name] = {
            "xml": model.file,
            "bodies": bodies,
            "impossible": [b["body"] for b in bodies if b["k_over_r"] and b["k_over_r"] > 1.0],
        }
    with open(out, "w") as f:
        json.dump(res, f, indent=1)
    for kind in ("robots", "grippers"):
        for name, d in res[kind].items():
            if "error" in d:
                print(f"{kind[:-1]:7s} {name:28s} ERROR {d['error'][:80]}")
                continue
            arm = " ".join(f"{a:.3g}" for a in d.get("armature", []))
            worst = max((b for b in d["bodies"] if b["k_over_r"]), key=lambda b: b["k_over_r"], default=None)
            w = f"worst k/r {worst['k_over_r']:.2f} ({worst['body']}, box {worst['equiv_box_side_max']:.3f} m)" if worst else ""
            print(f"{kind[:-1]:7s} {name:28s} impossible={len(d['impossible']):2d} {w}  armature=[{arm}]")


if __name__ == "__main__":
    main(sys.argv[1])
