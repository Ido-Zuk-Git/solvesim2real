"""Which robots have neighbouring collision shapes that MuJoCo tests, and do they touch?
python3 survey.py OUT.md [N]   (PYTHONPATH = an export)
MuJoCo skips contacts between a body and its parent, except when the parent is fixed to the world.  So for every robot class
(environment Lift, default gripper; Sawyer also on other bases, in Stack) this lists the pairs of a robot link / the fixed part it is
jointed to, with N random joint positions: how often the pair is in the contact list, and the smallest gap, read from the
contact list with the detection margin raised to 2 mm.  'joint pair' = the two bodies are parent and child in the model file;
'other fixed' = the link against another fixed part (pedestal, torso, legs)."""
import sys, collections, numpy as np, mujoco, robosuite as suite
from robosuite.robots import ROBOT_CLASS_MAPPING
out=sys.argv[1]; N=int(sys.argv[2]) if len(sys.argv)>2 else 200
rows=[]; other=[]; note=[]
def run(name,base="default",env="Lift"):
    try:
        e=suite.make(env,robots=name,base_types=base,has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False,seed=0); e.reset()
    except Exception as x:
        note.append(f"- {name} on {base}: not built: {type(x).__name__}: {str(x)[:110]}"); return
    m=e.sim.model._model; d=mujoco.MjData(m); d.qpos[:]=e.sim.data._data.qpos; q0=d.qpos.copy(); mujoco.mj_forward(m,d)
    bn=lambda b:mujoco.mj_id2name(m,1,int(b)) or ""; gn=lambda g:(mujoco.mj_id2name(m,5,int(g)) or str(g)).replace("robot0_","")
    W=m.body_weldid; ex={int(s) for s in m.exclude_signature}
    rob=lambda b:any(bn(b).startswith(p) for p in("robot0","gripper0","fixed_mount0","mobilebase0","leggedbase0","fixed_base0"))
    par=lambda w:W[m.body_parentid[w]]
    tested=lambda a,b:bool((m.geom_contype[a]&m.geom_conaffinity[b]) or (m.geom_contype[b]&m.geom_conaffinity[a]))
    G=[g for g in range(m.ngeom) if (m.geom_contype[g] or m.geom_conaffinity[g]) and rob(m.geom_bodyid[g])]
    P={}
    for i,a in enumerate(G):
        for b in G[i+1:]:
            A,B=int(m.geom_bodyid[a]),int(m.geom_bodyid[b]); wa,wb=W[A],W[B]
            if wa==wb or 0 not in(wa,wb) or not tested(a,b): continue
            L=A if wa else B; F=B if wa else A
            if par(W[L])!=0: continue
            lo,hi=sorted((A,B)); P[a,b]=("joint pair" if m.body_parentid[W[L]]==F else "other fixed",((lo<<16)+hi in ex) or ((hi<<16)+lo in ex))
    S=sorted({f"{gn(c.geom1)} / {gn(c.geom2)} ({c.dist*1e3:.3g} mm)" for c in d.contact[:d.ncon] if rob(m.geom_bodyid[c.geom1]) and rob(m.geom_bodyid[c.geom2])})
    note.append(f"- {name} on {base}: robot self-contacts at the start pose: {'; '.join(S) or 'none'}")
    rng=np.random.default_rng(0); jr=[j for j in range(m.njnt) if m.jnt_type[j] in(2,3) and rob(m.jnt_bodyid[j])]
    H=collections.Counter(); gap=collections.defaultdict(lambda:np.inf); m0=m.geom_margin.copy()
    for k in range(N if P else 0):
        d.qpos[:]=q0
        for j in jr:
            lo,hi=m.jnt_range[j] if m.jnt_limited[j] else (-3,3); d.qpos[m.jnt_qposadr[j]]=rng.uniform(lo,hi)
        for mar in(0,2e-3):
            m.geom_margin[:]=m0+mar; mujoco.mj_forward(m,d); seen={}
            for c in d.contact[:d.ncon]:
                q=(int(c.geom1),int(c.geom2)); q=q if q in P else q[::-1]
                if q in P: seen[q]=min(seen.get(q,np.inf),c.dist)
            for q,x in seen.items():
                if mar==0: H[q]+=1
                else: gap[q]=min(gap[q],x)
        m.geom_margin[:]=m0
    for q,(kind,x) in P.items():
        r=f"| {name} | {base} | {gn(q[0])} | {gn(q[1])} | {kind} | {'yes' if x else 'no'} | {H[q]}/{N} | {'above 2' if gap[q]==np.inf else f'{gap[q]*1e3:.3g}'} |"
        if kind=="joint pair" or H[q]: rows.append(r)
        else: other.append((name,base,gap[q]))
    e.close()
for n in list(ROBOT_CLASS_MAPPING): run(n)
for b in("RethinkMinimalMount","NullMount","OmronMobileBase"): run("Sawyer",b,"Stack")   # Lift ignores base_types
with open(out,"w") as f:
    f.write(__doc__.split("\n",2)[2]+"\n| robot | base | shape 1 | shape 2 | kind | excluded in the model | touching | smallest gap, mm |\n|---|---|---|---|---|---|---|---|\n"+"\n".join(rows))
    f.write(f"\n\n'Other fixed' pairs that never touch are not listed: {len(other)} pairs.\n\n"+"\n".join(note)+"\n")
print(open(out).read())
