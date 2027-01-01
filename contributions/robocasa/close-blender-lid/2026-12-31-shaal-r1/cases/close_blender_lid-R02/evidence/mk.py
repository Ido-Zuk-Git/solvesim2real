"""mk.py CLONE OUT.diff [FORCE_N] [FRICTION] : write the ring correction into the clone, save the diff, restore the clone."""
import subprocess, sys
clone, out = sys.argv[1:3]; force = sys.argv[3] if len(sys.argv) > 3 else "18.0"
mu = sys.argv[4] if len(sys.argv) > 4 else None
f = clone + "/robosuite/utils/binding_utils.py"
CLS = '''class LidRing:
    """Demo stand-in: the rubber sealing ring of a blender lid, which robocasa's lid and jar do not have.

    16 points on the ring, each with a radial spring against the jar wall and dry friction along it.  FORCE is the push (N) that
    slides the centred, level lid; the ring touches the wall over the last TRAVEL metres before the lid is home.
    """

    FORCE = @F@
    MU = 0.3
    TRAVEL = 0.008
    CHAMFER = 0.002  # the ring is squeezed gradually over this depth
    SQUEEZE = 0.001  # radial compression of the centred ring

    def __init__(self, model):
        name = lambda b: model.body(b).name
        lids = [b for b in range(model.nbody) if "blender" in name(b) and "auxiliary" in name(b) and name(b).endswith("_main")]
        walls = [b for b in range(model.nbody) if "blender" in name(b) and name(b).endswith("pitcher_main")]
        self.on = len(lids) == 1 and len(walls) == 1
        if not self.on:
            return
        self.lid, wall = lids[0], walls[0]
        d = mujoco.MjData(model)
        mujoco.mj_kinematics(model, d)
        wg = [g for g in range(model.ngeom) if model.geom_bodyid[g] == wall and model.geom_contype[g]]
        lg = [g for g in range(model.ngeom) if model.geom_bodyid[g] == self.lid and model.geom_contype[g]]
        adr = model.jnt_qposadr[model.body_jntadr[self.lid]]
        top = max(self._top(model, d, g) for g in wg)
        # centre and radius of the opening: rays from the inside, 10 mm below the rim
        c = np.append(np.mean([d.geom_xpos[g][:2] for g in wg], axis=0), top - 0.010)
        a = np.linspace(0, 2 * np.pi, 72, endpoint=False)
        for _ in range(4):
            r = np.array([self._ray(model, d, wg, c, [np.cos(t), np.sin(t), 0.0]) for t in a])
            ok = r < 0.2
            pts = c[:2] + r[ok, None] * np.column_stack([np.cos(a[ok]), np.sin(a[ok])])
            s = np.linalg.lstsq(np.column_stack([2 * pts, np.ones(len(pts))]), (pts**2).sum(1), rcond=None)[0]
            c[:2] = s[:2]
        self.centre, self.radius = c[:2].copy(), float(np.sqrt(s[2] + s[:2] @ s[:2]))
        # centre of the lid's plug in the lid frame: rays from outside, 3 mm above its lowest point
        d.qpos[adr : adr + 3], d.qpos[adr + 3 : adr + 7] = [0, 0, top + 1], [1, 0, 0, 0]
        mujoco.mj_kinematics(model, d)
        low = min(-self._top(model, d, g, -1) for g in lg)
        q = np.array([0.0, 0.0, low + 0.003])
        for _ in range(4):
            v = -np.column_stack([np.cos(a), np.sin(a), 0 * a])
            r = np.array([self._ray(model, d, lg, q - 0.2 * u, u) for u in v])
            pts = (q - 0.2 * v + r[:, None] * v)[r < 0.2, :2]
            s = np.linalg.lstsq(np.column_stack([2 * pts, np.ones(len(pts))]), (pts**2).sum(1), rcond=None)[0]
            q[:2] = s[:2]
        self.plug, self.plug_radius = np.array([*q[:2], 0.0]), float(np.sqrt(s[2] + s[:2] @ s[:2]))
        # height of the lid when home: lowered level along the axis until it touches the jar, at the turn where it goes lowest
        jar = name(wall)[: -len("pitcher_main")]
        self.home, self.top = 9.0, top
        for yaw in np.arange(8) * np.pi / 4:
            z, rot = top + 0.06, np.array([[np.cos(yaw), -np.sin(yaw)], [np.sin(yaw), np.cos(yaw)]])
            while z > top - 0.06:
                d.qpos[adr : adr + 3] = [*(self.centre - rot @ q[:2]), z]
                d.qpos[adr + 3 : adr + 7] = [np.cos(yaw / 2), 0, 0, np.sin(yaw / 2)]
                mujoco.mj_fwdPosition(model, d)
                b = model.geom_bodyid[d.contact.geom]
                if any(
                    (self.lid in p) and all(name(i).startswith(jar) for i in p) and h < -0.0005
                    for p, h in zip(b, d.contact.dist)
                ):
                    break
                z -= 0.001
            self.home = min(self.home, z)
        self.ang = np.linspace(0, 2 * np.pi, 16, endpoint=False)
        self.local = np.column_stack([np.cos(self.ang), np.sin(self.ang), 0 * self.ang]) * self.radius + self.plug
        normal = self.FORCE / self.MU / 16
        self.k = normal / self.SQUEEZE
        self.kt = min(self.k, 0.4 * model.body_mass[self.lid] / 16 / model.opt.timestep**2)
        self.k = min(self.k, self.kt)
        self.squeeze = normal / self.k
        self.ct = 0.5 * np.sqrt(self.kt * model.body_mass[self.lid] / 16)
        self.slip = np.zeros((16, 3))
        self.push = 0.0

    @staticmethod
    def _top(model, d, g, sign=1):  # highest point of a shape (sign -1: minus its lowest)
        m = sign * d.geom_xmat[g].reshape(3, 3)[2]
        return sign * d.geom_xpos[g][2] + m @ model.geom_aabb[g][:3] + np.abs(m) @ model.geom_aabb[g][3:]

    @staticmethod
    def _ray(model, d, geoms, p, v):
        best = 9.0
        for g in geoms:
            if model.geom_type[g] == mujoco.mjtGeom.mjGEOM_MESH:
                t = mujoco.mj_rayMesh(model, d, g, p, np.array(v))
            else:
                t = mujoco.mju_rayGeom(d.geom_xpos[g], d.geom_xmat[g], model.geom_size[g], p, np.array(v), int(model.geom_type[g]))
            best = t if 0 <= t < best else best
        return best

    def apply(self, model, d):
        if not self.on:
            return
        d.xfrc_applied[self.lid] = 0
        self.push = 0.0
        mat = d.xmat[self.lid].reshape(3, 3)
        pos = d.xpos[self.lid] + mat @ self.plug
        if pos[2] > self.home + 0.03 or np.hypot(*(pos[:2] - self.centre)) > 0.03 or mat[2, 2] < 0.9:
            self.slip[:] = 0
            return
        vel = np.zeros(6)
        mujoco.mj_objectVelocity(model, d, mujoco.mjtObj.mjOBJ_BODY, self.lid, vel, 0)
        arm = self.local @ mat.T
        p = d.xpos[self.lid] + arm
        v = vel[3:] + np.cross(vel[:3], arm)
        depth = self.home + self.TRAVEL - p[:, 2]
        out = p[:, :2] - self.centre
        rad = np.linalg.norm(out, axis=1)
        n = np.column_stack([out / rad[:, None], 0 * rad])
        ramp = np.clip(depth / self.CHAMFER, 0, 1)
        squeeze = np.maximum(ramp * self.squeeze + (rad - self.radius), 0) * (depth > 0)
        normal = self.k * squeeze
        # dry friction: a stiff spring along the wall that slides when it reaches MU * normal
        vt = v - (v * n).sum(1)[:, None] * n
        self.slip = np.where((normal > 0)[:, None], self.slip + vt * model.opt.timestep, 0.0)
        self.slip -= (self.slip * n).sum(1)[:, None] * n
        size = np.linalg.norm(self.slip, axis=1)
        self.slip *= np.minimum(1, self.MU * normal / self.kt / np.maximum(size, 1e-12))[:, None]
        ft = -self.kt * self.slip - self.ct * vt * (normal > 0)[:, None]
        big = np.linalg.norm(ft, axis=1)
        ft *= np.minimum(1, self.MU * normal / np.maximum(big, 1e-12))[:, None]
        f = -normal[:, None] * n + ft
        com = d.xipos[self.lid]
        d.xfrc_applied[self.lid, :3] = f.sum(0)
        d.xfrc_applied[self.lid, 3:] = np.cross(p - com, f).sum(0)
        self.push = float(f[:, 2].sum())


'''.replace("@F@", force)
s = open(f).read()
i = s.index("class MjSim:")
s = s[:i] + CLS + s[i:]
s = s.replace('''        self.data = MjData(self.model)

        # offscreen''', '''        self.data = MjData(self.model)
        self._lid_ring = LidRing(model)

        # offscreen''', 1)
s = s.replace('''        """Step2 (after actions are set)."""
''', '''        """Step2 (after actions are set)."""
        self._lid_ring.apply(self.model._model, self.data._data)
''', 1)
if mu:
    k = s.index("    def from_xml_string(cls, xml):")
    s = s[:k] + s[k:].replace("""        return cls(model)
""", """        for g in range(model.ngeom):  # demo: friction of lid on jar (MuJoCo's default 1.0 before); the fingers' own value still wins
            if "blender" in (model.body(model.geom_bodyid[g]).name or ""):
                model.geom_friction[g, 0] = @
        return cls(model)
""".replace("@", mu), 1)
open(f, "w").write(s)
g = ["git", "-C", clone]
subprocess.run(g + ["add", "-A"], check=True)
open(out, "wb").write(subprocess.run(g + ["diff", "--cached", "pjl-base"], check=True, capture_output=True).stdout)
subprocess.run(g + ["reset", "-q", "--hard", "pjl-base"], check=True)
