"""integral.py EXPORT SEED KI: the scene unchanged, except that the script adds an integral of its own pose action
(KI per second, only while the action is below 0.4 = 20 mm / 0.2 rad, |integral| <= 0.6).  KI = 0 is the scene itself."""
import sys, json, os
export, seed, ki = os.path.abspath(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])
sys.path[:0] = [export, "cases/two_arm_lift"]
import numpy as np, run as S
base_act = S.Controller.act
def act(self, obs, step):
    a = base_act(self, obs, step)
    if ki:
        I = self.__dict__.setdefault("I", np.zeros((2, 6)))
        for i in (0, 1):
            p = a[7 * i:7 * i + 6]
            for s in (slice(0, 3), slice(3, 6)):
                if np.linalg.norm(p[s]) < 0.4:
                    I[i, s] = np.clip(I[i, s] + ki / S.CONTROL_FREQ * p[s], -0.6, 0.6)
            a[7 * i:7 * i + 6] = np.clip(p + I[i], -1, 1)
    return a
S.Controller.act = act
r = S.run_episode(seed, variant="sawyer")
assert os.path.abspath(r["sim_file"]).startswith(export)
print(json.dumps(dict(ki=ki, seed=seed, success=r["success"], t_close=r["t_close_s"], elev=round(r["pot_elevation_mm"]), hash=r["state_hash"][:12])))
