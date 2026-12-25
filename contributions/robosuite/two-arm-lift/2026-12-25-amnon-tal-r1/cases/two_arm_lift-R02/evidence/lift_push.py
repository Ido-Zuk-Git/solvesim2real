"""Lift with one Sawyer and robosuite's default controller: ask the hand to move sideways (robot y) for 2 s. python3 lift_push.py OUT.csv (PYTHONPATH = an export)"""
import sys, numpy as np, robosuite as suite
rows=[]
for seed in range(3):
    e=suite.make("Lift",robots="Sawyer",has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False,control_freq=20,seed=seed,horizon=1000)
    o=e.reset(); m=e.sim.model._model; d=e.sim.data._data; a=np.zeros(e.action_dim); a[1]=1; a[-1]=-1
    j=m.joint("robot0_right_j0"); i,q=int(j.dofadr[0]),int(j.qposadr[0]); g={m.geom("robot0_link0_collision").id,m.geom("robot0_base_col").id}
    p0=o["robot0_eef_pos"].copy(); q0=d.qpos[q]; T=[]; n=0
    for k in range(40):
        o,*_=e.step(a); n+=any({int(c.geom1),int(c.geom2)}==g for c in d.contact[:d.ncon]); T.append(abs(d.ctrl[m.actuator("robot0_torq_right_j0").id]))
    p=o["robot0_eef_pos"]-p0; rows.append((seed,n/40,d.qpos[q]-q0,max(T),*(1e3*p)))
with open(sys.argv[1],"w") as f:
    f.write("seed,touch_fraction,joint0_turn_rad,max_motor0_Nm,hand_dx_mm,hand_dy_mm,hand_dz_mm\n")
    for r in rows: f.write(",".join(f"{x:.5g}" for x in r)+"\n")
print(open(sys.argv[1]).read())
