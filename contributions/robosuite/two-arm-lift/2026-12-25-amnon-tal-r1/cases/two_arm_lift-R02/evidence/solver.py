"""Contact values of the base/shoulder pair in every touching step of a log, against the closed form of the page.
python3 solver.py OUT.md LOG [LOG...]"""
import sys; sys.path.insert(0,"sim/tools/lib")
import numpy as np, rlr_log as RL, mujoco
out=open(sys.argv[1],"w"); pr=lambda s:(print(s),out.write(s+"\n"))
pr("| log | robot | touching steps before 2.4 s | share | depth, m | N/T min..max | peak N, N | peak torque, N m | closed form / logged torque, median (5..95 %) | joint inertia, kg m^2 |\n|---|---|---|---|---|---|---|---|---|---|")
for p in sys.argv[2:]:
    L=RL.Log(p); m=L.model(); d=mujoco.MjData(m); G=L.names["geom"]; T=len(L.time); row=np.repeat(np.arange(T),np.diff(L.contact_offset)[:T]); n0=int(2.4/m.opt.timestep)
    for r in (0,1):
        A,B=G.index(f"robot{r}_link0_collision"),G.index(f"robot{r}_base_col"); i=int(m.joint(f"robot{r}_right_j0").dofadr[0]); lb=int(m.geom_bodyid[A])
        k=np.isin(L.contact_geom1,(A,B))&np.isin(L.contact_geom2,(A,B))&(row<n0); rr=row[k]; f=L.contact_force[k]; ft=np.hypot(f[:,1],f[:,2]); tq=0.08*ft
        q=[]
        for j,t in zip(rr[::3],tq[::3]):
            d.qpos[:]=L.qpos[j]; d.qvel[:]=L.qvel[j]; d.ctrl[:]=L.ctrl[j]; mujoco.mj_forward(m,d)
            # inertia seen by joint 0 with the other joints free: 1/(M^-1)_ii
            e=np.zeros((1,m.nv)); e[0,i]=1; x=np.zeros((1,m.nv)); mujoco.mj_solveM(m,d,x,e); I=1/x[0,i]
            a0=d.qacc_smooth[i]; b=2/(0.95*0.02); Rn=(0.1/0.9)*m.body_invweight0[lb,0]; Rt=Rn/m.opt.impratio; At=0.08**2/I
            q.append((0.08*abs(0.08*a0+b*0.08*d.qvel[i])/(At+Rt+Rn),t,I))
        q=np.array(q); s=q[:,1]>1; ra=q[s,0]/q[s,1]
        pr(f"| {p.split('/')[-1]} | {r} | {len(rr)} | {len(rr)/n0:.3f} | {L.contact_dist[k].min():.3g} .. {L.contact_dist[k].max():.3g} | {(f[:,0]/ft)[tq>1].min():.4f}..{(f[:,0]/ft)[tq>1].max():.4f} | {f[:,0].max():.0f} | {tq.max():.0f} | {np.median(ra):.3f} ({np.percentile(ra,5):.3f}..{np.percentile(ra,95):.3f}) | {np.median(q[:,2]):.2f} |")
pr(f"last: A_t {At:.4g} 1/kg, R_n {Rn:.4g} 1/kg, R_t {Rt:.4g} 1/kg, b {b:.4g} 1/s")
