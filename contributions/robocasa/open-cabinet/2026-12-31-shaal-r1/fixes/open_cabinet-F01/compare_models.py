"""Compares compiled models value by value: robosuite with the stand-in on the pinned robocasa, against robocasa's fix branch.
usage: compare_models.py dump OUT.pkl ENV:SPLIT:SEED[:ROBOT] ...    then    compare_models.py diff A.pkl B.pkl"""
import pickle, sys, numpy as np
if sys.argv[1] == "dump":
    import mujoco, robosuite
    from robocasa.utils import env_utils
    orig = robosuite.make; res = {}
    robosuite.make = lambda **kw: orig(**{**kw, "has_offscreen_renderer": False, "use_camera_obs": False})
    for spec in sys.argv[3:]:
        name, split, seed, *rob = spec.split(":")
        env = env_utils.create_env(name, split=split, seed=int(seed), **({"robots": rob[0]} if rob else {})); env.reset(); m = env.sim.model._model
        res[spec] = {k: np.array(getattr(m, k)) for k in dir(m) if not k.startswith("_") and isinstance(getattr(m, k), (np.ndarray, int, float, bytes)) and not k.startswith("tex_data")}
        x = env.sim.model.get_xml(); m2 = mujoco.MjModel.from_xml_string(x)   # saved and restored
        res[spec]["restored_nu_nexclude"] = np.array([m2.nu, m2.nexclude]); env.close()
    pickle.dump(res, open(sys.argv[2], "wb"))
else:
    a, b = (pickle.load(open(p, "rb")) for p in sys.argv[2:4])
    for s in a:
        bad = [k for k in a[s] if a[s][k].shape != b[s][k].shape or not np.array_equal(a[s][k], b[s][k], equal_nan=a[s][k].dtype.kind == "f")]
        print(s, "fields", len(a[s]), "nu %d nexclude %d restored %s" % (a[s]["nu"], a[s]["nexclude"], b[s]["restored_nu_nexclude"]), "different:", bad or "none")
