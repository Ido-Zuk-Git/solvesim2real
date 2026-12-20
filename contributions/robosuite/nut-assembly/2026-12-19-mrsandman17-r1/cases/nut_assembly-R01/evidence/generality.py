"""Joint-5 torque of the Panda in other robosuite environments, default controller (OSC_POSE), seed 0.
Usage: PYTHONPATH=<export> $PY generality.py OUT.json
Per env: (a) zero action for 1 s; (b) one full-scale yaw command (drz = +1) for 0.25 s then zero for 0.75 s.
Reports peak |tau_5| (actuator_force of robot0_torq_j5, N m) and time above 12 N m (physics step 2 ms)."""
import json, sys
import numpy as np
import robosuite as suite
out = {}
for envname in ["Lift", "Stack", "PickPlaceCan", "Door", "NutAssemblySquare"]:
    res = {}
    for case, act in [("zero", np.zeros(7)), ("yaw_full", np.array([0, 0, 0, 0, 0, 1.0, -1]))]:
        env = suite.make(envname, robots="Panda", has_renderer=False, has_offscreen_renderer=False, use_camera_obs=False,
                         ignore_done=True, control_freq=20, seed=0)
        env.reset(); m, d = env.sim.model._model, env.sim.data._data
        a5 = m.actuator("robot0_torq_j5").id; taus = []
        orig = env.sim.step2 if hasattr(env.sim, "step2") else None
        for name in ("step", "step2"):
            o = getattr(env.sim, name)
            def w(*a, _o=o, **k):
                r = _o(*a, **k); taus.append(float(d.actuator_force[a5])); return r
            setattr(env.sim, name, w)
        for k in range(20):
            a = act if (case == "zero" or k < 5) else np.zeros(7)
            if case == "yaw_full" and k >= 5: a[-1] = -1
            env.step(a)
        t = np.abs(np.array(taus))
        res[case] = {"peak_abs_tau5_Nm": round(float(t.max()), 2), "time_over_12_s": round(float((t > 12).sum() * 0.002), 3)}
        env.close()
    out[envname] = res; print(envname, res, flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1)
