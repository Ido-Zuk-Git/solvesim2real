"""Reactive controller for close_blender_lid.

At every control step (20 Hz) it reads poses only: the lid, the blender's seat for the lid, the lid's handle (its place and
outline on the lid), the hand, the finger opening and the robot base.  It never reads masses, friction, gains or contacts.  It
does the task as the benchmark's human demonstrations do (sim/tools/demo_grasps.py, demo_motion.py): base still, hand from
above, fingers across the lid's handle, lift, carry above the jar, lower, open, go up; hand speed at most about 0.3 m/s.
"""

from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

PHASES = ["approach", "descend", "close", "lift", "carry", "slide", "lower", "release", "retreat"]
APPROACH, DESCEND, CLOSE, LIFT, CARRY, SLIDE, LOWER, RELEASE, RETREAT = range(9)
HOVER = 0.10  # m above the grasp point before going down
FRONT = 0.085  # m in front of the jar: the lid goes there first, because shelves and cabinets overhang the jar from behind
OVER = 0.003  # m between the underside of the lid's plug and its seat when the lid arrives over the jar
HIGH = 0.035  # m more than that at the place in front (demonstrations: about 0.08 at 0.10 m, 0.045 at 0.04 m above the seat;
#               lower here, because in some kitchens a shelf leaves only 17 mm above the seat)
DT = 0.05


class LidController:
    def __init__(self, env) -> None:
        self.env, self.sim = env, env.sim
        self.robot = env.robots[0]
        self.arm = self.robot.part_controllers["right"]
        self.site = self.robot.eef_site_id["right"]
        self.lid = f"{env.blender.blender_lid.name}_main"
        self.seat = np.asarray(env.blender.get_lid_closed_pos(env), float)
        self.dim = env.action_spec[0].shape[0]
        self.idx = self.robot.composite_controller._action_split_indexes
        self.fingers = [self.sim.model.get_joint_qpos_addr(f"gripper0_right_finger_joint{i}") for i in (1, 2)]
        self.phase, self.t, self.attempts, self.finished = APPROACH, 0, 1, False
        self.integral = np.zeros(3)
        self.grasp_point, self.grasp_axes, self.width = handle_grasp(self.sim.model._model, self.lid)
        self.low = plug_depth(self.sim.model._model, self.lid) + OVER
        self.high = self.low + HIGH
        self.level = np.zeros(3)  # turn added to the hand to keep the lid level (rotation vector)
        self.axis = None  # the finger direction chosen, in the lid frame
        self.hist = []
        self.target = 0.5
        self.passed = None  # whether the jar is out of the way between the hand and the lid

    # ------------------------------------------------------------------ what it sees
    def lid_pose(self):
        q = self.sim.data.get_body_xquat(self.lid)
        return self.sim.data.get_body_xpos(self.lid).copy(), R.from_quat(q[[1, 2, 3, 0]])

    def lid_tilt_deg(self) -> float:
        return float(np.degrees(np.arccos(np.clip(self.lid_pose()[1].as_matrix()[2, 2], -1, 1))))

    def hand(self):
        d = self.sim.data
        return d.site_xpos[self.site].copy(), d.site_xmat[self.site].reshape(3, 3).copy()

    def opening(self) -> float:
        q = self.sim.data.qpos
        return float(q[self.fingers[0]] - q[self.fingers[1]])

    # ------------------------------------------------------------------ what it does
    def go(self, phase: int) -> None:
        self.phase, self.t, self.hist = phase, 0, []
        self.integral[:] = 0

    def grasp_goal(self):
        p, r = self.lid_pose()
        _, mat = self.hand()
        if self.axis is None:  # the finger direction nearest to the present one: least turning
            now = mat[:, 0]  # the fingers slide along the grip site's x axis
            cand = [s * a for a in self.grasp_axes for s in (1, -1)]
            self.axis = max(cand, key=lambda a: float(np.dot(r.apply(a), now)))
        x = r.apply(self.axis)
        x = np.array([x[0], x[1], 0.0]) / np.hypot(x[0], x[1])
        z = np.array([0.0, 0.0, -1.0])
        return p + r.apply(self.grasp_point), np.column_stack([x, np.cross(z, x), z])

    def over_jar(self, p, goal):
        """The next point of a way over the front of the jar, when the jar stands between the hand and the lid."""
        if self.passed is None:
            a, b = p[:2] - self.seat[:2], goal[:2] - self.seat[:2]
            u = np.clip(-a @ (b - a) / max((b - a) @ (b - a), 1e-9), 0, 1)
            self.passed = not (np.linalg.norm(a + u * (b - a)) < 0.17 and 0 < u < 1)
        if self.passed:
            return None
        yaw = float(self.env.init_robot_base_ori[2])
        over = self.seat - 0.09 * np.array([np.cos(yaw), np.sin(yaw), 0.0]) + [0, 0, 0.05]
        if np.linalg.norm(over - p) < 0.03:
            self.passed = True
        if p[2] < over[2] - 0.03:  # up first
            over[:2] = p[:2]
        return over

    def command(self, pos, mat, grip: float, speed: float = 1.0, use_integral: bool = True) -> np.ndarray:
        """Hand pose -> the benchmark's delta action (base frame, 0.05 m and 0.5 rad at full scale)."""
        p, m = self.hand()
        err = pos - p
        if use_integral and np.linalg.norm(err) < 0.04:
            self.integral = np.clip(self.integral + err * 0.15, -0.04, 0.04)
        dp = err + self.integral
        dp *= min(1.0, 0.05 * speed / max(np.linalg.norm(dp), 1e-9))
        dr = (R.from_rotvec(self.level) * R.from_matrix(mat @ m.T)).as_rotvec()
        dr *= min(1.0, 0.25 / max(np.linalg.norm(dr), 1e-9))
        base = np.asarray(self.arm.origin_ori)
        a = np.zeros(self.dim)
        i, j = self.idx["right"]
        a[i : j] = np.concatenate([base.T @ dp / 0.05, base.T @ dr / 0.5])
        a[slice(*self.idx["right_gripper"])] = grip
        a[-1] = -1
        self.target = float(np.clip(self.target - 0.1 * np.sign(grip), 0, 1))  # where the fingers were told to be, 1 = open
        return np.clip(a, -1, 1)

    def act(self) -> np.ndarray:
        self.t += 1
        if self.t > (320 if self.phase == APPROACH else 240):  # 12 s in one phase: it hangs somewhere
            self.finished = True
        p, m = self.hand()
        lid, _ = self.lid_pose()
        if self.phase in (APPROACH, DESCEND, CLOSE):
            goal, mat = self.grasp_goal()
            self.mat = mat
            self.level[:] = 0
            if self.phase == APPROACH:
                up = goal + [0, 0, HOVER]
                over = self.over_jar(p, up)
                if over is not None:
                    return self.command(over, mat, -1)
                turned = np.arccos(np.clip((np.trace(mat @ m.T) - 1) / 2, -1, 1))
                if np.linalg.norm(up - p) < 0.012 and turned < 0.06:
                    self.go(DESCEND)
                far = float(np.linalg.norm((up - p)[:2]))
                if far > 0.10:  # come down on a slope, once clear of the jar
                    clear = np.linalg.norm(p[:2] - self.seat[:2]) > 0.16
                    up[2] = min(p[2], up[2] + 0.8 * (far - 0.10)) if clear else max(up[2], p[2])
                return self.command(up, mat, -1)
            if self.phase == DESCEND:
                if np.linalg.norm(goal - p) < 0.006 or self.t > 100:
                    self.go(CLOSE)
                    self.hold = goal
                return self.command(goal, mat, -1, 0.5)
            if self.t >= 12:
                self.go(LIFT)
                self.start = p.copy()
            return self.command(self.hold, mat, 1, 0.5)
        if self.phase in (LIFT, CARRY, SLIDE, LOWER):
            if self.opening() < 0.004 or np.linalg.norm(lid - p) > 0.20:  # the lid was lost: try again
                self.attempts += 1
                self.axis = None
                self.go(APPROACH)
                if self.attempts > 3:
                    self.finished = True
                return self.command(p + [0, 0, 0.05], self.mat, -1)
            off = self.seat - lid  # moves the lid, not the hand, to its place
            yaw = float(self.env.init_robot_base_ori[2])
            ahead = np.array([np.cos(yaw), np.sin(yaw), 0.0])  # the way the robot faces
            up = self.lid_pose()[1].as_matrix()[:, 2]
            if self.phase in (LIFT, CARRY, SLIDE):  # not while lowering: against the jar's rim it would wind up
                self.level += 0.1 * np.cross(up, [0.0, 0.0, 1.0])
                self.level *= min(1.0, 0.4 / max(np.linalg.norm(self.level), 1e-9))
            front = off - FRONT * ahead
            # the lid rises to its height only near the jar: far to the side and high up the arm would be at full stretch
            height = self.high - 0.6 * max(0.0, float(np.linalg.norm(front[:2])) - 0.17)
            if self.phase == LIFT:
                if self.t == 1:
                    self.floor = lid[2] + 0.10
                    out = lid[:2] - self.seat[:2]  # beside the jar, its handle is in the way: up along a line a little farther out
                    self.start[:2] += out * max(0.0, 0.235 / max(float(np.linalg.norm(out)), 1e-9) - 1)
                height = max(self.seat[2] + height, self.floor)
                self.hist.append(lid[2])
                still = len(self.hist) > 20 and lid[2] - self.hist[-12] < 0.004 and lid[2] > self.floor
                if lid[2] > height - 0.01 or still:  # high enough, or as high as the arm gets here
                    self.go(CARRY)
                return self.command(np.array([self.start[0], self.start[1], p[2] + height - lid[2]]), self.mat, 1, 1.0)
            if self.phase == CARRY:
                goal = np.array([front[0], front[1], max(self.seat[2] + height, self.floor) - lid[2]])
                if np.linalg.norm(goal) < 0.012:
                    self.go(SLIDE)
                goal[:2] *= min(1.0, 0.04 / max(np.linalg.norm(goal[:2]), 1e-9))  # height first
                return self.command(p + goal, self.mat, 1, 0.8)
            if self.phase == SLIDE:
                away = float(np.clip((np.dot(off, ahead) - 0.055) / (FRONT - 0.055), 0, 1))  # low before it is over the jar
                if np.linalg.norm(off[:2]) < 0.004 or (self.t > 30 and np.linalg.norm(off[:2]) < 0.02):
                    self.go(LOWER)
                return self.command(p + [off[0], off[1], off[2] + self.low + (self.high - self.low) * away], self.mat, 1, 0.4)
            tilt = self.lid_tilt_deg()
            if self.t == 1:
                self.backing, self.tries = False, 0
            if not self.backing and tilt > 2.5 and self.tries < 3:  # the plug caught on the rim: back off, level, a little aside
                self.backing, self.tries, self.hist = True, self.tries + 1, []
                self.since = self.t
            elif self.backing and ((tilt < 1.0 and off[2] < -0.8 * self.low) or self.t - self.since > 30):
                self.backing = False
                if self.tries == 3:  # level above the jar: let it drop the last centimetre
                    self.go(RELEASE)
            side = 0.0025 * min(self.tries, 1) * np.array([np.cos(2.4 * self.tries), np.sin(2.4 * self.tries)])
            if self.backing:
                return self.command(p + [off[0], off[1], off[2] + self.low + 0.003], self.mat, 1, 0.3, use_integral=False)
            self.hist.append(lid[2])
            stuck = len(self.hist) > 12 and self.hist[-12] - lid[2] < 0.001
            if stuck or self.t > 200:
                self.go(RELEASE)
            return self.command(p + [off[0] + side[0], off[1] + side[1], min(off[2], 0.0) - 0.01], self.mat, 1, 0.2, use_integral=False)
        if self.phase == RELEASE:
            if self.t == 1:
                # open just clear of the handle: in a lid with a sunken top, fingers opened wide wedge against its wall
                self.hold, self.wide = p.copy(), self.width + 0.001
            if self.t >= 14:
                self.go(RETREAT)
            return self.command(self.hold, self.mat, self.grip_to(self.wide), 0.5)
        if self.t > 80:
            self.finished = True
        risen = p[2] - self.hold[2]
        yaw = float(self.env.init_robot_base_ori[2])
        back = 0.14 * float(np.clip((risen - 0.05) / 0.05, 0, 1)) * np.array([np.cos(yaw), np.sin(yaw), 0.0])  # up, then also back
        return self.command(self.hold - back + [0, 0, 0.20], self.mat, self.grip_to(self.wide if risen < 0.04 else 0.08), 0.6)

    def grip_to(self, opening: float) -> float:
        """The gripper takes only open / close / stay: each step moves its target by a tenth of the full opening."""
        want = min(1.0, np.ceil(opening / 0.08 * 10 - 1e-6) / 10)
        return -1.0 if self.target < want - 0.01 else 1.0 if self.target > want + 0.01 else 0.0


def handle_grasp(m, lid_body: str):
    """Where to hold the lid, from the outline of its handle (the geom the benchmark names handle_main):
    (point in the lid frame, the possible finger directions in the lid frame, the width between the fingers)."""
    g = next(i for i in range(m.ngeom) if m.geom(i).name.endswith("_handle_main") and m.geom_bodyid[i] == m.body(lid_body).id)
    pos, size = m.geom_pos[g].copy(), m.geom_size[g]
    rot = R.from_quat(m.geom_quat[g][[1, 2, 3, 0]]).as_matrix()
    if m.geom_type[g] == 5:  # a round knob: any direction, in steps of 15 degrees
        axes = [np.array([np.cos(a), np.sin(a), 0.0]) for a in np.radians(np.arange(0, 180, 15))]
    else:  # a box: across a side that fits between the fingers (they open 80 mm)
        flat = [(size[k], rot[:, k]) for k in range(3) if abs(rot[2, k]) < 0.5]
        small = min(w for w, _ in flat)
        axes = [a for w, a in flat if w < 1.2 * small]  # a long handle is held across its narrow side
        axes = [np.array([a[0], a[1], 0.0]) / np.hypot(a[0], a[1]) for a in axes]
    if np.hypot(pos[0], pos[1]) < 0.03:  # a knob in the middle: near its top, as people do; deeper, the fingers wedge in a sunken lid
        pos[2] += abs(rot[2]) @ m.geom_aabb[g][3:] - 0.003
    else:  # a handle at the side: close to the lid, as people hold it; farther out the lid tips in the fingers
        pos[:2] *= 1 - 0.008 / np.hypot(pos[0], pos[1])
    return pos, axes, 2 * (size[0] if m.geom_type[g] == 5 else small)


def plug_depth(m, lid_body: str) -> float:
    """How far the lid reaches below its origin, from its outline: what must pass over the jar's rim."""
    low = 0.0
    for g in range(m.ngeom):
        if m.geom_bodyid[g] == m.body(lid_body).id and (m.geom_contype[g] or m.geom_conaffinity[g]):
            rot = R.from_quat(m.geom_quat[g][[1, 2, 3, 0]]).as_matrix()
            low = min(low, float(m.geom_pos[g][2] + rot[2] @ m.geom_aabb[g][:3] - np.abs(rot[2]) @ m.geom_aabb[g][3:]))
    return -low
