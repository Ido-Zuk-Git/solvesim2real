"""push_test.py RUN_DIR [FORCE_N ...]: lid and jar alone (kitchen model of a run): a level lid is pushed down by a slowly growing force.
Run with PYTHONPATH = the export of a corrected run. Prints the ring's geometry, and force against depth."""
import sys; sys.path.insert(0,"sim/tools/lib")
from scipy.spatial.transform import Rotation as R
import numpy as np, rlr_log as RL, mujoco
from robosuite.utils.binding_utils import LidRing
log=RL.Log(sys.argv[1]); m=log.model(); rr=log.meta["run_result"]
j=log.names["key_bodies"].index(rr["lid_body"]); end=log.body_xpos[-1,j]; ok=rr["success"]; q=log.body_xquat[-1,j]
_r=LidRing(m); jar=m.body(rr["blender_body"]).name
near=[g for g in range(m.ngeom) if m.geom_bodyid[g]==_r.lid or m.body(m.geom_bodyid[g]).name.startswith(jar[:-5])]
for g in set(range(m.ngeom))-set(near): m.geom_contype[g]=m.geom_conaffinity[g]=0
print(f"this run ended (success {ok}): lid at height {1e3*(end[2]-_r.home):.1f} mm above home, {1e3*np.hypot(*((end+R.from_quat(q[[1,2,3,0]]).apply(_r.plug))[:2]-_r.centre)):.1f} mm off the axis, tilt {rr['lid_tilt_deg']:.1f} deg")
for F in [float(x) for x in sys.argv[2:]] or [LidRing.FORCE]:
    LidRing.FORCE=F; r=LidRing(m); L=r.lid; adr=m.jnt_qposadr[m.body_jntadr[L]]; dof=m.body_dofadr[L]
    print(f"{rr['blender_model']} ring {F} N: lid {m.body_mass[L]:.4f} kg, opening radius {1e3*r.radius:.1f} mm, plug radius {1e3*r.plug_radius:.1f} mm, home z {r.home:.4f}, rim z {r.top:.4f}, k {r.k:.0f} N/m, squeeze {1e3*r.squeeze:.1f} mm")
    for tilt,dx in ((0,0),(3,0.002)):
        d=mujoco.MjData(m); d.qpos[:]=log.qpos[0]
        t=np.radians(tilt)/2
        d.qpos[adr:adr+7]=[r.centre[0]-r.plug[0]+dx,r.centre[1]-r.plug[1],r.home+0.012,np.cos(t),np.sin(t),0,0]
        r.slip[:]=0; peak=0; out=[]; force=0; W=m.body_mass[L]*9.81
        for i in range(2600):
            mujoco.mj_step1(m,d); r.apply(m,d)
            force=0 if i<500 else min(60,(i-500)*0.03)      # 15 N/s
            d.xfrc_applied[L,2]-=force
            mujoco.mj_step2(m,d)
            z=d.xpos[L,2]-r.home
            if i%200==199: out.append(f"{force:.0f}N:{1e3*z:.1f}")
            if z<0.0007: break
        c=np.degrees(np.arccos(min(1,d.xmat[L].reshape(3,3)[2,2])))
        print(f"   start tilt {tilt} deg, {1e3*dx:.0f} mm aside: height above home (mm) by push: {' '.join(out)} | end push {force:.1f} N + weight {W:.1f} N, height {1e3*z:.1f} mm, tilt {c:.1f} deg")
