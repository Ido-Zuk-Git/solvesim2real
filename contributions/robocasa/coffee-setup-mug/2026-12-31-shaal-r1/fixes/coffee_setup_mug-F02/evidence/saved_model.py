"""saved_model.py OTHER_TREE: the finger drive after every path that rebuilds the model: a fresh environment, a hard reset, the saved XML loaded again, and a
model XML recorded with OTHER_TREE's robosuite (as in a demonstration file). Prints gain, force limits and finger damping."""
import re, sys
import numpy as np, robosuite
from robosuite.utils.binding_utils import MjSim
def show(l, sim):
    m = sim.model._model; a = [i for i in range(m.nu) if "finger_joint" in m.actuator(i).name]; v = m.jnt_dofadr[m.actuator_trnid[a, 0]]
    print(f"{l}: gain {m.actuator_gainprm[a, 0]}, limits {m.actuator_forcerange[a].tolist()}, damping {m.dof_damping[v]}")
env = robosuite.make("Lift", robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, seed=0)
env.reset(); show("fresh", env.sim); env.reset(); show("after a reset", env.sim); x = env.sim.model.get_xml(); show("saved XML loaded again", MjSim.from_xml_string(x))
old = open(sys.argv[1] + "/robosuite/models/assets/grippers/panda_gripper.xml").read(); kp, fr, da = re.search(r'kp="(\d+)"', old)[1], re.search(r'forcerange="-\d+ (\d+)"', old)[1], re.search(r'name="finger_joint1".*?damping="(\d+)"', old)[1]
rec = x.replace('gainprm="10000"', f'gainprm="{kp}"').replace('biasprm="0 -10000"', f'biasprm="0 -{kp}"').replace('forcerange="-30 30"', f'forcerange="-{fr} {fr}"').replace('damping="410"', f'damping="{da}"')
env.reset_from_xml_string(env.edit_model_xml(rec)); show("recorded before the change", env.sim)
