"""check_model.py OUT SEED [SEED ...]: (run with PYTHONPATH=<export>) mass, inertia and closing torque of the scene's fridge door as compiled."""
import sys, json, numpy as np, mujoco; sys.path.insert(0, "cases/open_fridge")
import run as R
out=[]
for s in map(int, sys.argv[2:]):
    c=R.seeds()[s]; info=json.loads((R.HERE/"inputs"/f"demo_{c['demo']:03d}.json").read_text()); e=R.make_env(s,info["ep_meta"]); m=e.sim.model._model; d=e.sim.data._data
    J=m.joint([n for n in info["doors"] if "drawer" not in n][0]); a=J.dofadr[0]; b=J.bodyid[0]; M=np.zeros((m.nv,m.nv)); mujoco.mj_fullM(m,M,d.qM); mujoco.mj_forward(m,d)
    sub=[k for k in range(m.nbody) if k==b or m.body_parentid[k]==b]; g=[k for k in range(m.ngeom) if m.geom_bodyid[k] in sub and m.geom_group[k]==0]
    xr=np.array([np.abs(d.geom_xmat[k].reshape(3,3)@np.diag(m.geom_size[k]))[:, :].sum(1) if m.geom_type[k]==6 else np.zeros(3) for k in g]); lo=(d.geom_xpos[g]-xr).min(0); hi=(d.geom_xpos[g]+xr).max(0)
    arm=max(np.hypot(*(d.geom_xpos[k]-d.xanchor[J.id])[:2]) for k in g if "handle" in m.geom(k).name)
    r=dict(seed=s, fridge=info["cls"], subtree_mass=round(float(m.body_subtreemass[b]),2), I_hinge=round(float(M[a,a]),2), extent=[round(float(v),3) for v in hi-lo], r_handle=round(float(arm),3), frictionloss=float(m.dof_frictionloss[a]), damping=float(m.dof_damping[a]))
    t=[]
    for q in (0,.035,.07,.2):
        d.qpos[J.qposadr[0]]=q; d.qvel[:]=0; mujoco.mj_forward(m,d); t.append(round(float(d.qfrc_actuator[a]),2))
    r["seal_torque_Nm_at_0_.035_.07_.2"]=t; r["pull_to_open_N"]=round((r["frictionloss"]-t[0])/arm,1); out.append(json.dumps(r)); print("CHECK",out[-1],flush=True); e.close()
open(sys.argv[1],"w").write("\n".join(out)+"\n")
