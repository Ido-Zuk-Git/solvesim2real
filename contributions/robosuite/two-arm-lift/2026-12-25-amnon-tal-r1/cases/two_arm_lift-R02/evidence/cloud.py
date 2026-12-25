"""success of sawyer seeds with small harmless changes, with and without the exclusion: python3 cloud.py OUT BASE DIFFDIR SEEDS [NAME...]"""
import json,os,shutil,subprocess as s,sys
from concurrent.futures import ThreadPoolExecutor as T
O,B,D,sd=sys.argv[1:5]; a,b=map(int,sd.split("-")); seeds=range(a,b+1)
names=sys.argv[5:] or ["none","arm_up","arm_down","fric_up","fric_down","fin_up","fin_down","real","real_up","real_down"]
def run(j):
    k,n,q=j; o=f"{O}/{k}_{n}/{q}"
    if not os.path.exists(o+"/run.json"):
        c=["python3","sim/tools/run.py","--variant","sawyer","--seed",str(q),"--out",o,"--base",B,"--no-log"]
        if (k,n)!=("asis","none"): c+=["--diff",f"{D}/{k}_{n}.diff"]
        r=s.run(c,capture_output=True,text=True)
        if r.returncode: return j,None,r.stderr[-300:]
    return j,json.load(open(o+"/run.json"))["scene_metrics"]["success"],""
J=[(k,n,q) for n in names for k in("asis","excl") for q in seeds]
# the first run of a diff makes its export: do that alone per diff, then the rest
first=[j for j in J if j[2]==seeds[0]]; rest=[j for j in J if j[2]!=seeds[0]]
with T(int(os.environ.get("PJL_SLOTS",1))) as p: res={j:(v,e) for j,v,e in list(p.map(run,first))+list(p.map(run,rest))}
print("| change | as is: seeds",sd,"| n | with exclusion | n | gained | lost |\n|---|---|---|---|---|---|---|")
for n in names:
    A,E=[[res[k,n,q][0] for q in seeds] for k in("asis","excl")]; f=lambda v:"".join("?" if x is None else str(x) for x in v)
    print(f"| {n} | {f(A)} | {sum(x or 0 for x in A)} | {f(E)} | {sum(x or 0 for x in E)} | {sum(x==0 and y==1 for x,y in zip(A,E))} | {sum(x==1 and y==0 for x,y in zip(A,E))} |")
[print("ERR",j,e) for j,(v,e) in res.items() if v is None]
