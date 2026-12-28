"""good_grip.py EXPORT OUT.json VARIANT:SEED ... [--log DIR]: the scene's kitchens, robot, start and success test, but the recorded demonstration only
brings the hand within 12 cm of the knob; from there the arm grips the middle of the knob's bar squarely, turns, and grips again if needed.  It uses the benchmark's own action space
(relative hand pose, OSC, 20 Hz).  Is the corrected knob still usable for a robot that grips it well?"""
import json, sys, time
LOG = sys.argv[-1] if sys.argv[-2] == "--log" else None      # a full log of a single job, for $VIDEO
EXPORT, OUT, JOBS = sys.argv[1], sys.argv[2], sys.argv[3:-2 if LOG else None]
sys.path[:0] = [EXPORT, "cases/turn_off_stove", "sim/tools/lib"]
import numpy as np, mujoco, run as scene
import robocasa; assert robocasa.__file__.startswith(EXPORT)
import robosuite.utils.transform_utils as T
TAKE, STEPS, G = .12, 1100, {}      # take over within 12 cm of the knob; control steps
Follow = scene.Follower


class GoodGrip:
    def __init__(self, z, scale):
        self.follow, self.scale, self.n, self.err = Follow(z, scale), scale, STEPS, np.zeros(2); self.near = False
        z["knob_angle"] = np.resize(z["knob_angle"], STEPS); self.phase, self.k, self.sign, self.grips = "ready", 0, None, 0

    def __call__(self, t, pos, quat):
        env = G["env"]; m, d = env.sim.model._model, env.sim.data._data; name = lambda k, i: mujoco.mj_id2name(m, k, i) or ""
        if self.sign is None:
            j = self.j = mujoco.mj_name2id(m, 3, G["knob"]); b = m.jnt_bodyid[j]; gs = [g for g in range(m.ngeom) if m.geom_bodyid[g] == b and m.geom_contype[g]]
            self.box = [g for g in gs if m.geom_type[g] == 6][0]; self.disc = [g for g in gs if g != self.box][0]
            self.f1 = [i for i in range(m.njnt) if name(3, i).endswith("right_finger_joint1")][0]; self.site = [i for i in range(m.nsite) if name(6, i).endswith("right_grip_site")][0]
            self.pads = [g for g in range(m.ngeom) if "pad_collision" in name(5, g)]
        ax, c, R, s = d.xaxis[self.j], d.geom_xpos[self.box], d.geom_xmat[self.box].reshape(3, 3), m.geom_size[self.box]
        out = ax * np.sign(ax @ (c - d.geom_xpos[self.disc])); kk = int(np.argmax(abs(R.T @ ax))); thin = min([i for i in range(3) if i != kk], key=lambda i: s[i])
        f, a = d.xaxis[self.f1].copy(), None
        S = d.site_xpos[self.site].copy(); hand = d.xpos[m.site_bodyid[self.site]]; pad = np.mean([d.geom_xpos[g] for g in self.pads], axis=0)
        body = m.body_parentid[m.jnt_bodyid[self.f1]]; a = pad - d.xpos[body]; a -= f * (a @ f); a /= np.linalg.norm(a)
        close = R[:, thin].copy(); close *= np.sign(close @ f) or 1
        q = d.qpos[m.jnt_qposadr[self.j]]; self.sign = 1
        cen = d.xanchor[self.j] + ax * ((c - d.xanchor[self.j]) @ ax)
        front = (d.geom_xpos[self.disc] - cen) @ out + (m.geom_size[self.disc][1] if m.geom_type[self.disc] == 5 else 0)
        if not self.near:                                  # the recording brings the hand to the knob; from there on it is not used
            self.near = np.linalg.norm(pad - cen) < TAKE or t >= self.follow.n - 1
            return self.follow(t, pos, quat)
        depth = front + .003 + .011       # pads are 16 mm long, the finger ends 3 mm in front of the disc
        self.k += 1; hold = 1.0
        if self.phase in ("ready", "in"):
            hold = -1.0; self.close = close
            goal = cen + out * (depth + (.07 if self.phase == "ready" else 0))
        if self.phase == "turn":                           # lead the knob by up to 50 deg about its axis
            self.lead = min(self.lead + np.radians(40) / 20, np.radians(65))
        if self.phase in ("shut", "turn"):
            D = T.quat2mat(T.axisangle2quat(-ax * self.lead)); close = D @ self.c0; goal = cen + out * depth
        if self.phase == "out":
            hold = -1.0; close = f; goal = cen + out * (depth + .05)
        M = np.c_[close, np.cross(-out, close), -out]; N = np.c_[f, np.cross(a, f), a]; ew = T.quat2axisangle(T.mat2quat(M @ N.T)); pw = goal - (S + (pad - S) @ a * a)
        e, w = np.linalg.norm(pw), np.linalg.norm(ew)
        if self.phase == "ready" and (e < .012 and w < .08 or self.k > 100): self.phase, self.k = "in", 0
        elif self.phase == "in" and (e < .004 and w < .06 or self.k > 60): self.phase, self.k, self.c0, self.lead = "shut", 0, close.copy(), 0.0; self.grips += 1; G["grips"].append(round(float(e) * 1e3, 1))
        elif self.phase == "shut" and self.k > 12: self.phase, self.k = "turn", 0
        elif self.phase == "turn" and self.k > 60: self.phase, self.k = "out", 0
        elif self.phase == "out" and (e < .015 or self.k > 30): self.phase, self.k = "ready", 0
        if self.phase == "in": pw = pw * min(1, .010 / max(e, 1e-9))
        B = np.array(env.robots[0].part_controllers["right"].origin_ori)       # the base frame of the action space
        G["trace"].append((self.phase, round(float(np.degrees(q)), 1), round(float(e) * 1e3, 1), round(float(np.degrees(w)), 1)))
        return np.r_[np.clip(np.r_[B.T @ pw, B.T @ ew] / self.scale, -1, 1), hold, np.zeros(4), -1.0]


scene.Follower, scene.EXTRA_STEPS = GoodGrip, 0
res = {}
for job in JOBS:
    v, s = job.split(":"); t0 = time.time(); G.clear(); G["trace"], G["grips"] = [], []
    meta = json.loads((scene.HERE / "demos" / v / f"seed_{int(s):02d}.json").read_text()); G["knob"] = meta["knob_joint"]
    if LOG:
        import pathlib, rlr_log
        class Case:
            log_extras = staticmethod(scene.log_extras)
            def run_episode(seed, on_step, model_hook, **kw):
                return scene.run_episode(seed, on_step=on_step, model_hook=lambda env: (G.update(env=env), model_hook(env)), **kw)
        r = rlr_log.run_and_log(Case, int(s), pathlib.Path(LOG), variant=v)[1]["run_result"]
    else:
        r = scene.run_episode(int(s), model_hook=lambda env: G.update(env=env), variant=v)
    res[job] = {k: r[k] for k in ("success", "knob_angle_start_deg", "knob_angle_end_deg", "duration_s", "stove", "knob")} | {"hand_error_at_each_grip_mm": G["grips"], "trace": G["trace"][::10]}
    print("RESULT", job, {k: round(x, 1) if isinstance(x, float) else x for k, x in res[job].items() if k != "trace"}, round(time.time() - t0, 1), "s", flush=True)
    json.dump(res, open(OUT, "w"), indent=1)
