"""bare_lock.py OUT.json [SOLREF SOLIMP]: ("" = as in the fix; env SHARD=i/n: every n-th model) every mixer of the registry at its size, alone, built by RoboCasa's own StandMixer class with the fix.
Per model: largest head angle under an opening torque that ramps from 0 to 100 N m in 1 s (button free); the same with the button pressed at 5 N;
closing from half open and lifting again; button pressed 0.2 s and let go: where the button is 2 s later.
update_state runs every 25 steps, as in the kitchen (20 Hz). PYTHONPATH = robosuite export : fixed RoboCasa export."""
import json, os, sys
import mujoco, numpy as np, robocasa, yaml
from types import SimpleNamespace as NS
from robosuite.models.world import MujocoWorldBase
from robosuite.utils.binding_utils import MjSim
from robocasa.models.fixtures.stand_mixer import StandMixer
reg = yaml.safe_load(open(os.path.join(robocasa.__path__[0], "models/assets/fixtures/fixture_registry/stand_mixer.yaml")))
def build(k):
    cfg = {**reg["default"], **reg[k]}
    f = StandMixer(xml=cfg["xml"], name="stand_mixer", size=cfg["size"])
    w = MujocoWorldBase(enable_multiccd=True); w.merge_assets(f); w.worldbody.append(f.get_obj())
    for e in f.equality:
        for a, i in (("solref", 2), ("solimp", 3)):
            if len(sys.argv) > i and sys.argv[i]: e.set(a, sys.argv[i])
        w.equality.append(e)
    return f, NS(sim=MjSim.from_xml_string(w.get_xml()), rng=np.random.default_rng(0))
def run(f, env, T, torque=None, button=None, start=0.0):
    s = env.sim; s.reset(); m, d = s.model._model, s.data._data
    h, b = (m.joint(f._joint_names[n]) for n in ("head", "button_head_lock"))
    if start: d.qpos[h.qposadr[0]] = start * h.range[1]
    s.forward(); f.update_state(env); q, qb, act = [], [], []
    for i in range(int(T / 0.002)):
        t = i * 0.002
        d.qfrc_applied[:] = 0
        if torque: d.qfrc_applied[h.dofadr[0]] = torque(t)
        if button: d.qfrc_applied[b.dofadr[0]] = button(t)
        s.step()
        if (i + 1) % 25 == 0: f.update_state(env)
        q.append(d.qpos[h.qposadr[0]]); qb.append(d.qpos[b.qposadr[0]] / b.range[1]); act.append(int(d.eq_active[0]) if m.neq else -1)
    return np.degrees(np.array(q)), np.array(qb), np.array(act), float(np.degrees(h.range[1]))
out = {}
I, N = map(int, os.environ.get("SHARD", "0/1").split("/"))
for k in [k for k in reg if k.startswith("StandMixer")][I::N]:
    f, env = build(k); r = dict(pin=bool(len(f.equality)))
    q, _, a, top = run(f, env, 1.0, lambda t: 100 * t)
    r["max_deg_100Nm"] = float(q.max()); r["first_open_Nm"] = float(100 * 0.002 * np.argmax(q > 0.01 * top)) if (q > 0.01 * top).any() else None
    q, qb, a, _ = run(f, env, 1.5, lambda t: 40 * max(t - 0.5, 0), lambda t: 5.0)
    r["max_deg_button_held"] = float(q.max()); r["button_frac_held_0.5s"] = float(qb[249])
    q, _, a, _ = run(f, env, 4.0, lambda t: -5.0 if t < 2 else (0 if t < 2.5 else 60 * (t - 2.5)), start=0.5)
    r["closed_then_lifted_deg"] = [float(q[1200]), float(q[1250:].max())]
    q, qb, a, _ = run(f, env, 2.3, None, lambda t: 5.0 if t < 0.2 else 0.0)
    r["button_frac_pressed_and_2s_after"] = [float(qb[99]), float(qb[-1])]; r["pin_2s_after"] = int(a[-1])
    out[k] = r; print(k, r, flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1)
