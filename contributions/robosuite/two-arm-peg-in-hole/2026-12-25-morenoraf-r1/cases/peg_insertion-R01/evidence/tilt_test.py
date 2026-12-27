"""tilt_test.py OUT.csv RUN.json LABEL [RUN.json LABEL ...]: no robot, no controller.  The simulator's own peg (CylinderObject,
radius 28 mm, half length 130 mm) lies on its own plate (PlateWithHoleObject), along the plate's long solid strip; the plate is tilted
along the peg's axis; how far does the peg slide in 1 s?  Each RUN.json gives the export (simulator version) to load.
Run with: MUJOCO_GL=disabled CAP=4G pjl/capped.sh $PY tilt_test.py ..."""
import csv, json, os, subprocess, sys
import numpy as np

ANGLES = [15, 20, 25, 26, 27, 30, 35, 40, 44, 46, 50]

def child(export):
    sys.path.insert(0, export)
    import mujoco, robosuite
    from robosuite.models.objects import CylinderObject, PlateWithHoleObject
    assert os.path.realpath(robosuite.__file__).startswith(os.path.realpath(export)), robosuite.__file__
    def gattr(obj):                                     # the collision geoms, as the simulator writes them
        keep = ("type", "size", "pos", "friction", "solref", "solimp", "margin", "density", "condim")
        out = [{k: g.get(k) for k in keep if g.get(k)} for g in obj.get_obj().iter("geom")
               if (g.get("group") or "0") == "0"]
        return "".join("<geom " + " ".join(f'{k}="{v}"' for k, v in g.items()) + "/>" for g in out)
    peg = gattr(CylinderObject(name="peg", size=[0.028, 0.13], joints=None))
    plate = gattr(PlateWithHoleObject(name="hole"))
    # strip hole_g0: x in [-0.06, 0.06], y in [-0.17, 0.17]; the peg lies on it along y
    xml = f"""<mujoco><option timestep="0.002" cone="elliptic" impratio="20"/><worldbody><body>{plate}</body>
      <body name="peg" pos="0 0 0.0385" euler="90 0 0"><freejoint/>{peg}</body></worldbody></mujoco>"""
    m = mujoco.MjModel.from_xml_string(xml); d = mujoco.MjData(m); res = []
    for a in ANGLES:
        mujoco.mj_resetData(m, d)
        m.opt.gravity[:] = (0, 0, -9.81)
        for _ in range(250): mujoco.mj_step(m, d)       # settle flat, 0.5 s
        y0 = d.qpos[1]; r = np.deg2rad(a)
        m.opt.gravity[:] = (0, -9.81 * np.sin(r), -9.81 * np.cos(r))
        for _ in range(500): mujoco.mj_step(m, d)
        mu = max((c.friction[0] for c in d.contact[:d.ncon]), default=float("nan"))
        res.append([a, 1e3 * abs(d.qpos[1] - y0), mu])
    print(json.dumps(res))

if sys.argv[1] == "--child":
    child(sys.argv[2])
else:
    out, rest = sys.argv[1], sys.argv[2:]
    rows = [["version", "tilt_deg", "tan_tilt", "slide_in_1s_mm", "contact_mu"]]
    for run, lab in zip(rest[::2], rest[1::2]):
        r = subprocess.run([sys.executable, __file__, "--child", json.load(open(run))["export"]], capture_output=True, text=True)
        if r.returncode: sys.exit(r.stderr[-2000:])
        for a, s, mu in json.loads(r.stdout.strip().splitlines()[-1]):
            rows.append([lab, a, round(float(np.tan(np.deg2rad(a))), 3), round(s, 2), mu])
    csv.writer(open(out, "w")).writerows(rows)
    print(open(out).read())
