"""coast.py OUT.json CSV_ASIS CSV_FIX I_ASIS I_FIX Q0: from the instant the as-is door passes Q0 untouched, integrate I a = -(tc + d v + k q) with each inertia and compare to both logs."""
import csv,json,sys
out,fa,ff,Ia,If,q0=sys.argv[1],sys.argv[2],sys.argv[3],*map(float,sys.argv[4:7])
rd=lambda f:[[float(x) for x in r] for r in list(csv.reader(open(f)))[1:]]
def coast(q,v,I,h=.001):
    t=0
    while v>0 and q<1.5708: v-=h*(1+v+.05*q)/I; q+=h*v; t+=h
    return round(q,4),round(v,4),round(t,3)
res={}
for n,f,I in (("as_is",fa,Ia),("corrected",ff,If)):
    r=[x for x in rd(f) if x[1]>=q0]
    if not r: res[n]="never reaches q0"; continue
    r=r[0]; end=max(x[1] for x in rd(f))
    res[n]=dict(t=r[0],q=r[1],v=r[2],contacts=r[4],I=I,predicted_stop_q_v_t=coast(r[1],r[2],I),with_other_I=coast(r[1],r[2],If if I==Ia else Ia),logged_max_q=end)
json.dump(res,open(out,"w"),indent=1); print(json.dumps(res,indent=1))
