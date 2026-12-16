"""Adapted from runs/review/randomize.py. Test feasibility of the shipped inertia perturbation on the Panda wrist."""
from pathlib import Path
import os,json
import numpy as np
import robosuite
from robosuite.utils.mjmod import DynamicsModder
assert Path(robosuite.__file__).resolve().parents[1]==Path(os.environ['PYTHONPATH'])
env=robosuite.make("Lift",robots="Panda",use_camera_obs=False,has_offscreen_renderer=False,
                   initialization_noise=None,seed=3,hard_reset=False)
env.reset()
m=env.sim.model._model
link=m.body("robot0_link7")
orig=link.inertia.copy()
mod=DynamicsModder(env.sim,body_names=[link.name],geom_names=[],joint_names=[],
        randomize_density=False,randomize_viscosity=False,randomize_mass=False,
        randomize_position=False,randomize_quaternion=False)
np.random.seed(0)
draws=[]
for _ in range(100):
    mod.randomize()
    draws.append(link.inertia.copy())
t=np.array(draws)
margin=t.sum(1)-2*t.max(1)
i=margin.argmin()
print(json.dumps(dict(body=link.name,worst_possible=.98*orig.sum()-2*orig.max(),original=orig.tolist(),min_margin=margin[i],worst=t[i].tolist(),
                      draw=int(i),invalid=int(sum(margin<0)),n=len(t),max_change=float(abs(t/orig-1).max()))))
env.close()
