"""Scripted controllers for other tasks of the benchmark; joint targets at 25 Hz from the scene's own kinematics (cases/plugin/kin.py)."""
import numpy as np

from kin import expm, fk, ik, pose, rotvec

DOWN = np.array([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]])  # hand x down, closing along the world's y
TIP = 0.150  # link6 to the middle of the finger tips (m), near the 0.155 of the plug's demonstrated grasp


def smooth(s):
    return s * s * s * (10 - 15 * s + 6 * s * s)


def objects(env, labels):
    lm = env.scene_manager.layout_manager
    d = {}
    for k in labels:
        i = lm.get_instance_name(0, k)
        p, q = lm.get_instance_pose(inst_name=i, env_idx=0)
        box = np.array(lm.get_instance_bbox_vertices(inst_name=i, env_idx=0), float).reshape(-1, 3)
        d[k] = (np.asarray(p, float), np.asarray(q, float), box.max(0) - box.min(0))
    return d


SLOW = []  # set by plug_slow
BLOCKS = ("block_0", "block_1", "block_2")


def measure(env):
    if SLOW:
        return {"slow": SLOW}
    o = objects(env, BLOCKS)
    p = sorted((v[0] for v in o.values()), key=lambda x: x[2])
    return {"xy_offset_mm": [round(float(np.linalg.norm(p[i + 1][:2] - p[i][:2])) * 1e3, 2) for i in range(2)],
            "z_steps_mm": [round(float(p[i + 1][2] - p[i][2]) * 1e3, 2) for i in range(2)]}


def stack_blocks(env, base, qnow):
    """Picks each block from above and stacks it on the first one, which stays where it is nearest the middle."""
    q = {s: np.zeros(6) for s in base}
    grip = {s: 1.0 for s in base}
    act = lambda: {s: (q[s].copy(), grip[s]) for s in base}  # noqa: E731

    def solve(s, H, near):
        best = None
        for q0 in (near, *(np.array(z) * (1 if s == "right" else np.array([-1, 1, 1, 1, -1, -1.0])) for z in
                           ([0, 1.8, 1.4, -1.1, 0, 0], [0.4, 1.9, 1.6, -1.2, 0, 0.4], [-0.4, 1.4, 1.0, -1.1, 0, -0.4]))):
            x, ep, er = ik(base[s], H, q0)
            x = (x + np.pi) % (2 * np.pi) - np.pi
            k = (ep > 1e-3 or er > 1e-2, np.abs(x - near).max())
            if best is None or k < best[0]:
                best = (k, x)
        if best[0][0]:
            print(f"scripted: no exact IK for {s} at {H[:3, 3]}")
        return best[1]

    def joints(s, goal, n):
        q0 = q[s].copy()
        for i in range(1, n + 1):
            q[s] = q0 + smooth(i / n) * (goal - q0)
            yield act()

    def line(s, H, n):
        H0 = fk(base[s], q[s])
        for i in range(1, n + 1):
            u, M = smooth(i / n), np.eye(4)
            M[:3, 3] = H0[:3, 3] + u * (H[:3, 3] - H0[:3, 3])
            M[:3, :3] = expm(u * rotvec(H[:3, :3] @ H0[:3, :3].T)) @ H0[:3, :3]
            q[s] = ik(base[s], M, q[s])[0]
            yield act()

    def hold(n):
        for _ in range(n):
            yield act()

    def hand(p, dz=0.0):
        H = np.eye(4)
        H[:3, :3] = DOWN
        H[:3, 3] = np.asarray(p) + [0, 0, TIP + dz]
        return H

    o = objects(env, BLOCKS)
    print("scripted: blocks", {k: (v[0].round(3).tolist(), v[2].round(4).tolist()) for k, v in o.items()})
    ground = min(BLOCKS, key=lambda k: abs(o[k][0][0]))
    height = 0.0
    for k in sorted((b for b in BLOCKS if b != ground), key=lambda b: abs(o[b][0][0])):
        height += o[k][2][2]
        p = objects(env, BLOCKS)[k][0]
        s = "right" if p[0] > 0 else "left"
        yield from joints(s, solve(s, hand(p, 0.09), q[s]), 28)
        yield from line(s, hand(p), 14)
        yield from hold(2)
        grip[s] = 0.0
        yield from hold(12)
        yield from line(s, hand(p, 0.14), 14)
        t = objects(env, BLOCKS)[ground][0] + [0, 0, height + 0.002]
        yield from joints(s, solve(s, hand(t, 0.06), q[s]), 28)
        yield from hold(4)
        yield from line(s, hand(t), 14)
        yield from hold(4)
        grip[s] = 1.0
        yield from hold(12)
        yield from line(s, hand(t, 0.09), 12)
        yield from joints(s, np.zeros(6), 28)
    while True:
        yield act()


def plug_slow(env, base, qnow, factor=2):
    """The scene's own controller (cases/plugin/controller.py) with every motion and pause `factor` times longer.  Layouts with one
    handover then need about 390 of the 400 steps the benchmark allows."""
    from controller import Controller

    SLOW.append(factor)

    class Slow(Controller):
        def joint_move(self, goals, n):
            yield from super().joint_move(goals, factor * n)

        def line_move(self, goals, n, ease=True):
            yield from super().line_move(goals, factor * n, ease)

        def hold(self, n):
            yield from super().hold(factor * n)

    def observe():
        o = objects(env, ("charger", "socket"))
        return {"q": qnow(), **{k: pose(v[0], v[1]) for k, v in o.items()}}

    gen = Slow(base).run(observe())
    act = next(gen)
    while True:
        yield act
        act = gen.send(observe())
