"""restore.py OUT.json TASK SEED [--save DIR] [--from DIR]: masses and inertias of the objects live and after a save and restore, for both save paths:
A = env.model.get_xml() (collect_demos.py), B = env.sim.model.get_xml() (robomimic wrapper get_state, robosuite DataCollectionWrapper by default); restored as
the wrapper's reset_to does: edit_model_xml, then reset_from_xml_string. --save: keep both XML files. --from: also restore the files another tree saved.
Which robocasa: py.sh TREE; EXPORT=<export of a run.json> for the stand-in."""
import argparse, contextlib, json, os, sys
import numpy as np
p = argparse.ArgumentParser(); p.add_argument("out"); p.add_argument("task"); p.add_argument("seed", type=int); p.add_argument("--save"); p.add_argument("--from", dest="src"); a = p.parse_args()
with contextlib.redirect_stdout(sys.stderr):
    import robocasa, robosuite
    from robosuite.controllers import load_composite_controller_config
    np.random.seed(a.seed)
    env = robosuite.make(env_name=a.task, robots="PandaOmron", controller_configs=load_composite_controller_config(controller=None, robot="PandaOmron"), has_renderer=False,
        has_offscreen_renderer=False, ignore_done=True, use_camera_obs=False, seed=a.seed, obj_instance_split="pretrain", translucent_robot=False); env.reset()
    m = env.sim.model._model; objs = {k: m.body(env.obj_body_id[k]).name for k in env.objects}
    def grab():  # objects: mass of all their bodies, sorted principal inertias of the heaviest; every other named body: its own mass
        m = env.sim.model._model; r = {}; mine = set()
        for n in objs.values():
            t = [i for i in range(m.nbody) if m.body_rootid[i] == m.body_rootid[m.body(n).id]]; mine |= set(t); h = max(t, key=lambda i: m.body_mass[i])
            r[n] = (float(m.body_mass[t].sum()), np.sort(m.body_inertia[h]))
        r.update({m.body(i).name: (float(m.body_mass[i]), None) for i in range(m.nbody) if i not in mine and m.body(i).name}); return r
    live = grab(); X = dict(A=env.model.get_xml(), B=env.sim.model.get_xml())
    if a.save:
        os.makedirs(a.save, exist_ok=True)
        for k, x in X.items(): open(f"{a.save}/{a.task}_{a.seed}_{k}.xml", "w").write(x)
    if a.src: X.update({f"recorded_{k}": open(f"{a.src}/{a.task}_{a.seed}_{k}.xml").read() for k in "AB"})
    R = {}
    for k, x in X.items(): env.reset_from_xml_string(env.edit_model_xml(x)); R[k] = grab()
r = dict(task=a.task, seed=a.seed, robocasa=robocasa.__file__, robosuite=robosuite.__file__, objects={}, other_bodies_changed={})
for o, n in objs.items():
    r["objects"][o] = dict(live_g=1e3 * live[n][0], **{f"{k}_g": 1e3 * v[n][0] for k, v in R.items()},
        inertia_rel_err={k: float(np.abs(v[n][1] / live[n][1] - 1).max()) for k, v in R.items()})
for k, v in R.items(): r["other_bodies_changed"][k] = sum(abs(v[n][0] - live[n][0]) > 1e-6 * max(live[n][0], 1e-9) for n in live if n in v and n not in objs.values())
json.dump(r, open(a.out, "w"), indent=1); print("\n".join(f"{a.task} {o}: " + " ".join(f"{k} {v:.1f}" for k, v in q.items() if k.endswith("_g")) for o, q in r["objects"].items()))
