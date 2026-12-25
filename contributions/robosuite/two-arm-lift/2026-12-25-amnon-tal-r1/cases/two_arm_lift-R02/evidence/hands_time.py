"""What each hand does over time in the runs that end with the pot raised and tilted: python3 hands_time.py OUT.md LOGDIR RUN...   (RUN e.g. a1 a4 c1)"""
import sys; sys.path.insert(0,"sim/tools/lib")
import numpy as np, rlr_log as RL
f=open(sys.argv[1],"w"); w=lambda s:(print(s),f.write(s+"\n"))
w("e: sideways distance from the middle of the hand to the bar; height: middle of the finger tips above the bar's centre; opening: finger joint l - joint r in mm (about 22 open, -24 fully closed); touching: finger geoms touching the pot, L and R\n")
for p in sys.argv[3:]:
    L=RL.Log(f"{sys.argv[2]}/{p}"); n=L.names["geom"]; K=L.names["key_geoms"]; pot=L.names["key_bodies"].index("pot_root"); Q=L.names["qpos"]
    q=L.body_xquat[:,pot]; tilt=np.degrees(np.arccos(np.clip(1-2*(q[:,1]**2+q[:,2]**2),-1,1))); ph=[L.meta["phase_names"][i] for i in L.phase]
    ev=[(float(L.time[i]),ph[i]) for i in range(len(ph)) if i==0 or ph[i]!=ph[i-1]]; tl=next(t for t,x in ev if x=="lift")
    w(f"\n## {'as is' if p[0]=='a' else 'corrected'}, seed {p[1:]}: phases {', '.join(f'{x} {t:.2f} s' for t,x in ev)}\n")
    w("| time, s | pot height, mm | tilt, deg | robot 0: e, height, opening, touching | rise of its bar, mm | hand 0 rise since the lift started, mm | robot 1: e, height, opening, touching | rise of its bar, mm | hand 1 rise, mm |\n|---|---|---|---|---|---|---|---|---|")
    j0=int(tl/.002)
    for t in [2.0,2.3,3,4,5,tl-.9,tl-.02]+[tl+x for x in(.1,.25,.5,.75,1,1.25,1.5,1.75,2,2.5,4)]+[24.9]:
        i=int(round(t/.002)); c=[]
        for r in(0,1):
            h=K.index(f"pot_handle{r}_c"); g=[K.index(f"gripper{r}_right_{s}_fingertip_g0") for s in"lr"]; d=[K.index(f"gripper{r}_right_{s}_fingerpad_g0") for s in"lr"]
            ax=L.geom_xmat[i,h].reshape(3,3)[:,1]; e=1e3*np.dot(np.mean(L.geom_xpos[i][g+d],0)-L.geom_xpos[i,h],ax); z=1e3*(np.mean(L.geom_xpos[i][g,2])-L.geom_xpos[i,h,2])
            s=L.contact_slice(i); tch="".join(S for S,k in(("L","_l_finger"),("R","_r_finger")) if any((n[a].startswith(f"gripper{r}") and k in n[a] and n[b].startswith("pot_")) or (n[b].startswith(f"gripper{r}") and k in n[b] and n[a].startswith("pot_")) for a,b in zip(L.contact_geom1[s],L.contact_geom2[s])))
            jj=[k for k,x in enumerate(Q) if x.startswith(f"gripper{r}_right")]; B=L.names["key_bodies"].index(f"gripper{r}_right_gripper_base")
            c.append(f"{abs(e):.0f}, {z:.0f}, {(L.qpos[i,jj[0]]-L.qpos[i,jj[1]])*1e3:.0f}, {tch or '-'} | {1e3*(L.geom_xpos[i,h,2]-L.geom_xpos[0,h,2]):.0f} | {1e3*(L.body_xpos[i,B,2]-L.body_xpos[j0,B,2]):.0f}")
        w(f"| {t:.2f} | {1e3*(L.body_xpos[i,pot,2]-L.body_xpos[0,pot,2]):.0f} | {tilt[i]:.1f} | {c[0]} | {c[1]} |")
