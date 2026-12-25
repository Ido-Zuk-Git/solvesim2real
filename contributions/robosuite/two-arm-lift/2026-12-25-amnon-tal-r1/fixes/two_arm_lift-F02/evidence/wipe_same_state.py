"""The same recorded states stepped with both models: does the model change itself cost time?  python3 wipe_same_state.py PREFIX_AS_IS PREFIX_FIXED"""
import sys, time, numpy as np, mujoco
P=dict(zip(("as is","fixed"),sys.argv[1:3])); M={k:mujoco.MjModel.from_binary_path(p+".mjb") for k,p in P.items()}
print("| states of | rounds | mj_step with the as-is model, us | with the fixed model, us | difference, median of rounds |\n|---|---|---|---|---|")
for w,p in P.items():
    X=np.concatenate([np.load(f"{p}_{s}.npy") for s in range(4)]); T={k:[] for k in M}
    for r in range(24):
        for k in (list(M) if r%2 else list(M)[::-1]):
            m=M[k]; d=mujoco.MjData(m); t=0.0
            for x in X:
                d.qpos[:]=x[:m.nq]; d.qvel[:]=x[m.nq:m.nq+m.nv]; d.ctrl[:]=x[m.nq+m.nv:]; d.qacc_warmstart[:]=0; t0=time.perf_counter()
                for _ in range(5): mujoco.mj_step(m,d)
                t+=time.perf_counter()-t0
            T[k].append(1e6*t/len(X)/5)
    a,f=np.array(T["as is"]),np.array(T["fixed"]); print(f"| the {w} run | {len(a)} | {np.median(a):.1f} | {np.median(f):.1f} | {100*(np.median(f/a)-1):+.1f} % |")
