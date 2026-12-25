"""Positions drawn in Figure 1: python3 layout.py OUT.json LOG"""
import sys, json; sys.path.insert(0,"sim/tools/lib")
import numpy as np, rlr_log as RL, mujoco
L=RL.Log(sys.argv[2]); m=L.model(); d=mujoco.MjData(m); K=L.names["key_geoms"]; o={}
for t in (0.96,2.28):
    j=int(round(t/.002)); d.qpos[:]=L.qpos[j]; mujoco.mj_kinematics(m,d); u=o[str(t)]={}
    for r in (0,1):
        u[f"arm{r}"]=[d.body(f"robot{r}_{b}").xpos.round(4).tolist() for b in("right_l0","right_l1","right_l2","right_l3","right_l4","right_l5","right_l6","right_hand")]
        u[f"sphere{r}"]=d.geom(f"robot{r}_link0_collision").xpos.round(5).tolist(); u[f"base{r}"]=d.body(f"robot{r}_base").xpos.round(4).tolist()
        f=[d.geom(f"gripper{r}_right_{s}_fingertip_g0").xpos for s in "lr"]; h=d.geom(f"pot_handle{r}_c"); c=h.xmat.reshape(3,3)[:,1]
        u[f"tips{r}"]=[x.round(4).tolist() for x in f]; u[f"bar{r}"]=h.xpos.round(4).tolist(); u[f"across{r}"]=c.round(4).tolist()
        u[f"tip_gap_mm{r}"]=1e3*(abs((f[0]-f[1])@c)-.008); u[f"miss_mm{r}"]=1e3*((f[0]+f[1])/2-h.xpos)@c; u[f"tip_height_over_bar_top_mm{r}"]=1e3*(min(f[0][2],f[1][2])-.0185-h.xpos[2]-.01)
        u[f"turn{r}"]=float(L.qpos[j,m.joint(f"robot{r}_right_j0").qposadr[0]]-L.qpos[0,m.joint(f"robot{r}_right_j0").qposadr[0]])
    u["pot"]=d.body("pot_root").xpos.round(4).tolist(); u["potR"]=d.body("pot_root").xmat.round(4).tolist()
json.dump(o,open(sys.argv[1],"w")); [print(k,a,b) for k in o for a,b in o[k].items()]
