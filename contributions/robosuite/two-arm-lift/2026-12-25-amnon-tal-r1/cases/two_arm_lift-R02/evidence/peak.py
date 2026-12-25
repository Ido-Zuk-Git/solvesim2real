"""The hardest touching step before 2.4 s, robot 0: python3 peak.py OUT.md LOG"""
import sys; sys.path.insert(0,"sim/tools/lib")
import numpy as np, rlr_log as RL, mujoco
L=RL.Log(sys.argv[2]); m=L.model(); d=mujoco.MjData(m); G=L.names["geom"]; T=len(L.time); row=np.repeat(np.arange(T),np.diff(L.contact_offset)[:T])
A,B=G.index("robot0_link0_collision"),G.index("robot0_base_col"); i=int(m.joint("robot0_right_j0").dofadr[0])
k=np.flatnonzero(np.isin(L.contact_geom1,(A,B))&np.isin(L.contact_geom2,(A,B))&(row<1200)); k=k[np.argmax(L.contact_force[k,0])]; j=row[k]
d.qpos[:]=L.qpos[j]; d.qvel[:]=L.qvel[j]; d.ctrl[:]=L.ctrl[j]; mujoco.mj_forward(m,d)
e=np.zeros((1,m.nv)); e[0,i]=1; x=e*0; mujoco.mj_solveM(m,d,x,e); I=1/x[0,i]; b=2/(.95*.02); f=L.contact_force[k]; w0,w1=L.qvel[j,i],L.qvel[j+1,i]; Tq=.08*np.hypot(f[1],f[2])
s=f"t = {L.time[j]:.3f} s\nomega before {w0:.4f}, after {w1:.4f} rad/s, ratio {w1/w0:.3f}; 1 - b dt = {1-b*m.opt.timestep:.3f}\nI = {I:.3f} kg m^2 (other joints free); alpha0 = {d.qacc_smooth[i]:.3f} rad/s^2; logged alpha = {L.qacc[j,i]:.3f} rad/s^2; -b omega = {-b*w0:.3f}\nN = {f[0]:.1f} N, T = {np.hypot(f[1],f[2]):.1f} N, contact torque l T = {Tq:.1f} N m; I (|alpha0| + b |omega|) = {I*(abs(d.qacc_smooth[i])+b*abs(w0)):.1f} N m; motor {L.qfrc_actuator[j,i]:.1f} N m\ndt = {m.opt.timestep}, b = {b:.2f} 1/s, body invweight0 {m.body_invweight0[m.geom_bodyid[A],0]:.4g} 1/kg\nmass carried by joint 0 (link 0 and everything after it): {m.body_subtreemass[m.geom_bodyid[A]]:.2f} kg, weight {9.81*m.body_subtreemass[m.geom_bodyid[A]]:.0f} N\n"
open(sys.argv[1],"w").write(s); print(s)
