"""set_pos.py OUT.json: OpenStandMixerHead (kitchen 7, StandMixer006), closed and pinned; the head is then opened in mid-episode with set_head_pos(1.0).
Head angle after 1 control step and after 10, without and with a call of update_state right after set_head_pos. PYTHONPATH as bare_lock.py.
The two rows differ only on commit 54aa82d; from d325436 on, set_head_pos calls update_state itself. evidence/set_pos.json holds both versions."""
import json, sys, numpy as np, robosuite, robocasa
from robosuite.controllers import load_composite_controller_config
env = robosuite.make("OpenStandMixerHead", robots="PandaOmron", controller_configs=load_composite_controller_config(controller=None, robot="PandaOmron"),
    has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False, ignore_done=True, seed=0, layout_ids=7, style_ids=7)
out = {}
for sync in (False, True):
    env.reset(); a = np.zeros(env.action_dim); a[-1] = -1; q = []
    pin0 = env.sim.data.eq_active.tolist()
    for _ in range(3): env.step(a)
    env.stand_mixer.set_head_pos(env, 1.0)
    if sync: env.stand_mixer.update_state(env)
    for _ in range(10): env.step(a); q.append(float(env.stand_mixer._head_value))
    out["with_sync" if sync else "without_sync"] = dict(pin_after_reset=pin0, head_after_1=q[0], head_after_10=q[-1], pin_end=env.sim.data.eq_active.tolist())
print(out); json.dump(out, open(sys.argv[1], "w"), indent=1)
