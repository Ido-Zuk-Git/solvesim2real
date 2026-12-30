"""transitions.py OUT.json STYLE [CONTROL_FREQ]: CloseStandMixerHead in one kitchen (layout 1, style STYLE), robot at rest, torque on the head's hinge and force on the button.
Every transition of the lock, against what a real pin does. PYTHONPATH as bare_lock.py (robosuite export : fixed RoboCasa export)."""
import json, sys, numpy as np, robosuite, robocasa
from robosuite.controllers import load_composite_controller_config
style, freq = int(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 20
env = robosuite.make("CloseStandMixerHead", robots="PandaOmron", controller_configs=load_composite_controller_config(controller=None, robot="PandaOmron"),
    has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, seed=0, layout_ids=1, style_ids=style, control_freq=freq)
env.reset(); sm = env.stand_mixer; out = dict(mixer=sm.file.split("/")[-2] if hasattr(sm, "file") else sm.name, control_freq=freq)
a = np.zeros(env.action_dim); a[-1] = -1
def ids():
    m = env.sim.model._model; return [m.joint(sm._joint_names[n]) for n in ("head", "button_head_lock")]
def go(T, head=0.0, button=0.0):
    d = env.sim.data._data; h, b = ids(); top = 0.0
    for _ in range(round(T * freq)):
        d.qfrc_applied[h.dofadr[0]] = head; d.qfrc_applied[b.dofadr[0]] = button
        env.step(a); top = max(top, sm._head_value)
    return dict(head=round(float(sm._head_value), 4), head_max=round(float(top), 4), button=round(float(sm.get_joint_state(env, [b.name])[b.name]), 3),
                pin=[int(x) for x in d.eq_active], success=bool(env._check_success()))
out["1 reset, head open"] = go(0.2)
out["2 closed by hand"] = go(4.0, head=-8)
out["3 let go"] = go(0.5)
out["4 lifted, 40 N m, button free"] = go(1.0, head=40)
out["5 button 5 N, no lift"] = go(1.0, button=5)
out["6 button 5 N and 25 N m lift"] = go(2.0, head=25, button=5)
state = env.sim.get_state().flatten(); xml = env.sim.model.get_xml(); meta = env.get_ep_meta()
def restore(x, st):  # as reset_to in playback_dataset.py
    env.set_ep_meta(meta); env.reset(); env.reset_from_xml_string(env.edit_model_xml(x)); env.sim.reset()
    env.sim.set_state_from_flattened(st); env.sim.forward(); env.update_state()
restore(xml, state); out["7 recorded with the pin, restored open"] = go(0.5)
import xml.etree.ElementTree as ET
r = ET.fromstring(xml)
for e in r.findall("equality"): r.remove(e)
restore(ET.tostring(r, encoding="unicode"), state); go(4.0, head=-8); out["8 recorded without the pin: closed, then lifted 25 N m"] = go(1.5, head=25)
json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out, indent=0))
