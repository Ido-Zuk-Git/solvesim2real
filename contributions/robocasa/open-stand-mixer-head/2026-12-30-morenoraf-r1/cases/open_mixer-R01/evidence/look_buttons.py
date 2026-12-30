"""look_buttons.py OUT.png MODEL [MODEL ...]: picture of each RoboCasa mixer model from the button's side, with the head-lock button in red."""
import os, sys
os.environ.setdefault("MUJOCO_GL", "egl"); os.environ.setdefault("LIBGL_ALWAYS_SOFTWARE", "1")
import mujoco, numpy as np
from PIL import Image, ImageDraw
out, models = sys.argv[1], sys.argv[2:]
rows = []
for m in models:
    f = f"downloads/robocasa-assets/fixtures/stand_mixers/{m}/model.xml"
    s = mujoco.MjSpec.from_file(f); s.visual.global_.offwidth = 480; s.visual.global_.offheight = 480
    s.worldbody.add_light(pos=[1, -1, 2], dir=[-1, 1, -2], diffuse=[.8, .8, .8]); s.worldbody.add_light(pos=[-1, -1, 2], dir=[1, 1, -2], diffuse=[.8, .8, .8])
    M = s.compile(); d = mujoco.MjData(M); mujoco.mj_forward(M, d)
    r = mujoco.Renderer(M, 480, 480); o = mujoco.MjvOption(); o.geomgroup[:] = [0, 1, 0, 0, 0, 0]
    b = mujoco.mj_name2id(M, mujoco.mjtObj.mjOBJ_BODY, "button_head_lock"); j = M.body_jntadr[b]
    bg = [g for g in range(M.ngeom) if M.geom_bodyid[g] == b and M.geom_group[g] == 1]
    p = np.mean([d.geom_xpos[g] for g in bg], 0)
    side = np.sign(p[0]) or 1.0
    vis = [g for g in range(M.ngeom) if M.geom_group[g] == 1]
    lo = np.min([d.geom_xpos[g] - M.geom_rbound[g] for g in vis], 0); hi = np.max([d.geom_xpos[g] + M.geom_rbound[g] for g in vis], 0)
    ims = []
    for red in (False, True):
        for look, dist, az in (((lo + hi) / 2, 1.3 * np.max(hi - lo), 180 if side > 0 else 0), (p, .35 * np.max(hi - lo), 150 if side > 0 else 30)):
            c = mujoco.MjvCamera(); c.lookat[:] = look; c.distance = dist; c.azimuth = az; c.elevation = -20
            r.update_scene(d, c, o)
            if red:
                for i in range(r.scene.ngeom):
                    if r.scene.geoms[i].objid in bg and r.scene.geoms[i].objtype == mujoco.mjtObj.mjOBJ_GEOM:
                        r.scene.geoms[i].rgba[:] = [1, 0, 0, 1]; r.scene.geoms[i].matid = -1
            ims.append(r.render().copy())
    im = Image.fromarray(np.hstack([ims[0], ims[2], ims[1], ims[3]])); t = "slide %.1f mm" % (1e3 * M.jnt_range[j][1]) if M.jnt_type[j] == 2 else "hinge %.0f deg" % np.degrees(M.jnt_range[j][1])
    ImageDraw.Draw(im).text((8, 8), f"{m[-3:]}  {t}", fill=(255, 90, 90), font_size=52); rows.append(np.array(im)); r.close()
Image.fromarray(np.vstack(rows)).save(out)
