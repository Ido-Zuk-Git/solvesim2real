"""playback.py EXPORT DEMOS.hdf5 N[,N...] [own]: plays the recorded actions of robomimic Can demonstrations open loop, the way
robosuite/scripts/playback_demonstrations_from_hdf5.py --use-actions does: the environment is rebuilt from the demonstration's own
recorded model XML, set to its first state, and stepped with its actions. With `own` the XML is not loaded: the model is the code's.
Prints finger drive, delay, start and speed of the first closing, and the success at the end."""
import json, os, sys
exp = os.path.realpath(sys.argv[1]); sys.path.insert(0, exp)
import h5py, numpy as np, robosuite
assert os.path.realpath(robosuite.__file__).startswith(exp)
f = h5py.File(sys.argv[2], "r"); info = json.loads(f["data"].attrs["env_args"]); own = "own" in sys.argv[4:]
env = robosuite.make(info["env_name"], **{**info["env_kwargs"], "seed": 0})
for n in sys.argv[3].split(","):
    d = f[f"data/demo_{n}"]
    env.reset()
    if not own:
        env.reset_from_xml_string(env.edit_model_xml(d.attrs["model_file"]))
    env.sim.reset(); env.sim.set_state_from_flattened(d["states"][0]); env.sim.forward()
    r, m = env.robots[0], env.sim.model._model
    q = r._ref_gripper_joint_pos_indexes["right"]; j = env.sim.model.joint_name2id("gripper0_right_finger_joint1")
    c = r.composite_controller.part_controllers["right_gripper"]
    T, W, acts = [], [], d["actions"][()]
    fn = "step2" if env.lite_physics else "step"; orig = getattr(env.sim, fn)
    def st(*a, **k):
        orig(*a, **k); T.append(float(env.sim.data.time)); W.append(float(np.ptp(env.sim.data.qpos[q])) * 1e3)
    setattr(env.sim, fn, st)
    k = int(np.argmax(acts[:, -1] > 0)); i0 = None
    for s, a in enumerate(acts):
        if s == k: i0, t0, w0 = len(W), float(env.sim.data.time), float(np.ptp(env.sim.data.qpos[q])) * 1e3
        env.step(a)
    setattr(env.sim, fn, orig)
    t, x = np.array(T[i0:i0 + 500]) - t0, w0 - np.array(W[i0:i0 + 500]); e = x.max()
    a, b = int(np.argmax(x > .2 * e)), int(np.argmax(x > .8 * e)); v = (x[b] - x[a]) / (t[b] - t[a])
    print(f"demo {n}: XML {'of the code' if own else 'recorded'}, damping {m.dof_damping[m.jnt_dofadr[j]]:.0f}, kp {m.actuator_gainprm[r._ref_joint_gripper_actuator_indexes['right'][0], 0]:.0f}, "
          f"delay {getattr(c, 'delay_steps', 0) * env.sim.model.opt.timestep:.1f} s | closing starts {t[a] - x[a] / v:.3f} s, {v:.0f} mm/s | success {int(env._check_success())}", flush=True)
