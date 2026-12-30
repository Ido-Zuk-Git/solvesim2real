"""observations.py EXPORT OUT.txt: what the Wipe environment gives a policy (names and shapes), and the friction it compiles (run with $PY)."""
import sys

sys.path.insert(0, sys.argv[1])
import numpy as np
import robosuite

e = robosuite.make("Wipe", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, use_object_obs=True, seed=0)
obs = e.reset()
m = e.sim.model
g = m.geom_name2id("table_collision")
lines = ["observations of Wipe (default settings):"] + [f"  {k} {np.shape(v)}" for k, v in obs.items()]
lines += [f"names with 'force' or 'torque': {[k for k in obs if 'force' in k or 'torque' in k] or 'none'}",
          f"table_collision friction {np.round(m.geom_friction[g], 5).tolist()}, priority {int(m.geom_priority[g])}"]
pads = [i for i in range(m.ngeom) if m.geom_contype[i] and "wiping_surface" in (m.geom_id2name(i) or "") or "wiping_corner" in (m.geom_id2name(i) or "")]
lines += [f"pad geoms that can touch: {len(pads)}, sliding friction {sorted({float(m.geom_friction[i][0]) for i in pads})}, priority {sorted({int(m.geom_priority[i]) for i in pads})}"]
open(sys.argv[2], "w").write("\n".join(lines) + "\n")
print("\n".join(lines[-3:]))
