"""survey.py OUT.md : every contact geom of robosuite whose torsional friction exceeds what sliding friction on the whole geom can give.
Compiles every XML object, gripper, robot (with its base) and environment of the robosuite on PYTHONPATH.
ceiling = sliding coefficient x geom_rbound (radius of the geom's bounding sphere, an upper bound for any contact patch's radius)."""
import sys, inspect, collections
import mujoco, numpy as np, robosuite as rs
from robosuite.models.objects import xml_objects
from robosuite.models.objects.objects import MujocoXMLObject
from robosuite.models.world import MujocoWorldBase
def gripper(g):
    w = MujocoWorldBase(); w.merge(rs.models.grippers.gripper_factory(g))
    return w.get_model(mode="mujoco")
def compiled(obj):
    w = MujocoWorldBase(); w.merge_assets(obj); w.worldbody.append(obj.get_obj())
    return w.get_model(mode="mujoco")
rows = collections.OrderedDict(); n = 0
def scan(where, m):
    global n
    n += 1
    for i in range(m.ngeom):
        if not (m.geom_contype[i] or m.geom_conaffinity[i]): continue
        s, t, r = m.geom_friction[i]; rb = m.geom_rbound[i]; cap = s * rb if rb > 0 else np.inf
        if t > 0.0101:
            rows.setdefault((where, f"{s:.3g} {t:.3g} {r:.3g}", int(m.geom_condim[i])), []).append((m.geom(i).name, cap, t > cap))
for nm, c in inspect.getmembers(xml_objects, inspect.isclass):
    if issubclass(c, MujocoXMLObject) and c is not MujocoXMLObject and c.__module__ == xml_objects.__name__:
        for kw in ({"lock": False}, {"lock": True}) if nm == "DoorObject" else ({},):
            scan(f"object {nm}{' ' + str(kw) if kw else ''}", compiled(c(name="obj", **kw)))
for g in sorted(x for x in rs.ALL_GRIPPERS if x):
    scan(f"gripper {g}", gripper(g))
two = lambda e: e.startswith("TwoArm")
def env(e, r):
    x = rs.make(e, robots=r, has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False)
    m = x.sim.model._model; scan(f"environment {e} / {r}", m); x.close()
for e in sorted(rs.ALL_ENVIRONMENTS):
    if "Humanoid" in e: env(e, "GR1"); continue
    env(e, ["Panda", "Panda"] if two(e) else "Panda")
for r in sorted(rs.ALL_ROBOTS):
    try: env("Lift", r)
    except Exception as x: print("skipped", r, type(x).__name__, str(x)[:100])
L = [f"{n} models compiled; geoms that can touch something and have a torsional coefficient above 0.01 m", "", "| model | friction (sliding, torsional m, rolling m) | condim | geoms | sliding x bounding radius (m) | above it |", "|---|---|---|---|---|---|"]
for (w, f, c), v in rows.items():
    L.append(f"| {w} | {f} | {c} | {len(v)}: {', '.join(x[0] or '(unnamed)' for x in v[:4])}{' ...' if len(v) > 4 else ''} | {min(x[1] for x in v):.3f} to {max(x[1] for x in v):.3f} | {sum(x[2] for x in v)} of {len(v)} |")
open(sys.argv[1], "w").write("\n".join(L) + "\n"); print("\n".join(L))
