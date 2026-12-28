"""Rendering helpers for logged runs (used by video.py): frame renderer, cameras, labels.

States are replayed from the log (qpos, qvel, act, ctrl, warm start) with mj_forward, so any row of any
logged run can be rendered without re-running the case (the re-solved contacts/forces equal the logged ones).
Needs MUJOCO_GL=egl, or cgl on macOS (set automatically if unset).
"""

from __future__ import annotations

import os
import sys

os.environ.setdefault("MUJOCO_GL", "cgl" if sys.platform == "darwin" else "egl")

import mujoco
import numpy as np
import rlr_log as RL
from matplotlib import font_manager
from PIL import Image, ImageDraw, ImageFont

# Cameras of the cube_lifting example scene (robosuite Lift, Panda); other scenes get the generic default_cameras().
# name -> camera dict.  lookat: [x,y,z] | "body:NAME" | "geom:NAME" | list of those (mean).
CASE_CAMERAS = {
    "side": {"azimuth": 120, "elevation": -15, "distance": 0.36, "lookat": "body:cube_main"},
    "front": {"azimuth": 180, "elevation": -12, "distance": 0.36, "lookat": "body:cube_main"},
    "close": {
        "azimuth": 150,
        "elevation": -22,
        "distance": 0.15,
        "lookat": ["geom:gripper0_right_finger1_pad_collision", "geom:gripper0_right_finger2_pad_collision"],
    },
}


def default_cameras(log):
    names = set(log.names["body"]) | set(log.names["geom"])
    if "cube_main" in names and "gripper0_right_finger1_pad_collision" in names:
        return {k: dict(v) for k, v in CASE_CAMERAS.items()}
    first = log.names["key_bodies"][0]
    look = f"body:{first}"
    return {
        "side": {"azimuth": 90, "elevation": -15, "distance": 0.8, "lookat": look},
        "front": {"azimuth": 180, "elevation": -15, "distance": 0.8, "lookat": look},
        "top": {"azimuth": 90, "elevation": -75, "distance": 0.8, "lookat": look},
    }


def _font(size, bold=False):
    path = font_manager.findfont(font_manager.FontProperties(family="DejaVu Sans", weight="bold" if bold else "normal"))
    return ImageFont.truetype(path, size)


load_model = RL.load_model


class FrameRenderer:
    """Renders rows of one log with contact points / force arrows."""

    def __init__(self, log, tile_w, tile_h, geoms="visual", contact_points=True, contact_force=True) -> None:
        self.log = log
        self.m = load_model(log)
        self.m.vis.global_.offwidth = max(int(self.m.vis.global_.offwidth), tile_w)
        self.m.vis.global_.offheight = max(int(self.m.vis.global_.offheight), tile_h)
        self.d = mujoco.MjData(self.m)
        self.w, self.h = tile_w, tile_h
        self.r = mujoco.Renderer(self.m, tile_h, tile_w)
        self.opt = mujoco.MjvOption()
        self.opt.flags[mujoco.mjtVisFlag.mjVIS_CONTACTPOINT] = 1 if contact_points else 0
        self.opt.flags[mujoco.mjtVisFlag.mjVIS_CONTACTFORCE] = 1 if contact_force else 0
        self.opt.geomgroup[:] = 0
        if geoms in ("visual", "both"):
            self.opt.geomgroup[1] = 1
        if geoms in ("collision", "both"):
            self.opt.geomgroup[0] = 1
        self.m.vis.scale.contactwidth = 0.025
        self.m.vis.scale.contactheight = 0.01
        self.m.vis.scale.forcewidth = 0.012
        self.K = None
        self.names = {
            "body": {n: i for i, n in enumerate(log.names["body"])},
            "geom": {n: i for i, n in enumerate(log.names["geom"])},
        }

    def close(self) -> None:
        self.r.close()

    def set_state(self, j) -> None:
        lg, d, m = self.log, self.d, self.m
        d.qpos[:] = lg.qpos[j]
        d.qvel[:] = lg.qvel[j]
        if m.na:
            d.act[:] = lg.act[j]
        jj = j if lg.step_valid[j] else j - 1
        d.ctrl[:] = lg.ctrl[jj]
        if j > 0:
            d.qacc_warmstart[:] = lg.qacc[j - 1]
        d.time = float(lg.time[j])
        mujoco.mj_forward(m, d)

    def _lookat(self, spec):
        specs = spec if isinstance(spec, list) and spec and isinstance(spec[0], str) else [spec]
        if isinstance(spec, list) and spec and not isinstance(spec[0], str):
            return np.asarray(spec, float)
        pts = []
        for s in specs:
            kind, name = s.split(":", 1)
            pts.append(self.d.xpos[self.names["body"][name]] if kind == "body" else self.d.geom_xpos[self.names["geom"][name]])
        return np.mean(pts, axis=0)

    def camera(self, cam):
        c = mujoco.MjvCamera()
        c.type = mujoco.mjtCamera.mjCAMERA_FREE
        c.lookat[:] = self._lookat(cam["lookat"])
        c.azimuth, c.elevation, c.distance = cam["azimuth"], cam["elevation"], cam["distance"]
        return c

    def calibrate(self, j, cam):
        """arrow length (m) per (N * vis.map.force), measured from the generated scene geoms."""
        self.set_state(j)
        sl = self.log.contact_slice(j)
        F = np.linalg.norm(self.log.contact_force_world()[sl], axis=1) if sl.stop > sl.start else np.zeros(0)
        if F.size == 0 or F.max() < 1e-9:
            return None
        self.m.vis.map.force = 1.0
        self.r.update_scene(self.d, camera=self.camera(cam), scene_option=self.opt)
        sc = self.r.scene
        lens = [
            sc.geoms[i].size[2]
            for i in range(sc.ngeom)
            if sc.geoms[i].type == mujoco.mjtGeom.mjGEOM_ARROW2 and sc.geoms[i].category == mujoco.mjtCatBit.mjCAT_DECOR
        ]
        if not lens:
            return None
        return max(lens) / F.max()

    def render(self, j, cam, map_force=None):
        self.set_state(j)
        if map_force is not None:
            self.m.vis.map.force = float(map_force)
        self.r.update_scene(self.d, camera=self.camera(cam), scene_option=self.opt)
        return self.r.render().copy()


# ----------------------------------------------------------------------------- composition
def stamp(img, lines, corner="tl", size=22, bg=(0, 0, 0, 170), fg=(255, 255, 255)):
    im = Image.fromarray(img).convert("RGBA")
    ov = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    f = _font(size, bold=True)
    wmax = max(dr.textlength(t, font=f) for t in lines)
    hh = size + 4
    box_w, box_h = int(wmax + 10), hh * len(lines) + 6
    x0 = 0 if "l" in corner else im.size[0] - box_w
    y0 = 0 if "t" in corner else im.size[1] - box_h
    dr.rectangle([x0, y0, x0 + box_w, y0 + box_h], fill=bg)
    for i, t in enumerate(lines):
        dr.text((x0 + 5, y0 + 3 + i * hh), t, font=f, fill=fg)
    return np.asarray(Image.alpha_composite(im, ov).convert("RGB"))


def nearest_rows(log_a, rows_a, log_b):
    ta = log_a.time[rows_a]
    return [int(np.argmin(np.abs(log_b.time - t))) for t in ta]


# ----------------------------------------------------------------------------- planning
