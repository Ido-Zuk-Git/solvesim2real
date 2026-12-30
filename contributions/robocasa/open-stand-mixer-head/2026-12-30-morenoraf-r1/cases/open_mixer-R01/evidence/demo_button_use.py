"""demo_button_use.py OUT.txt: how far the published demonstrations move the head and the head-lock button (full simulator states)."""
import glob,gzip,sys,numpy as np,xml.etree.ElementTree as ET
from multiprocessing import Pool
def one(d):
    try:
        r=ET.fromstring(gzip.open(d+"/model.xml.gz").read()); i=0; idx={}
        for j in r.find("worldbody").iter():
            if j.tag=="freejoint" or (j.tag=="joint" and j.get("type")=="free"): i+=7; continue
            if j.tag!="joint": continue
            n=j.get("name") or ""
            if n.startswith("stand_mixer") and n.endswith(("_head_joint","button_head_lock_joint")): idx["b" if "button" in n else "h"]=(i,[float(v) for v in j.get("range").split()])
            i+=4 if j.get("type")=="ball" else 1
        s=np.load(d+"/states.npz")["states"]; ok=s.shape[1]>1+i
        (h,hr),(b,br)=idx["h"],idx["b"]; H=s[:,1+h]/hr[1]; Bq=(s[:,1+b]-br[0])/(br[1]-br[0]); k=np.argmax(H>0.03) if (H>0.03).any() else len(H)
        return H.max(),H.min(),Bq[:k+1].max(),Bq.max(),Bq.min(),ok
    except Exception as e: return repr(e)[:150]
if __name__=="__main__":
    sys.stdout=open(sys.argv[1],"w")
    for S in ("target","pretrain"):
        ds=sorted(glob.glob(f"downloads/demos-{S}/**/extras/episode_*",recursive=True)); R=Pool(3).map(one,ds)
        good=np.array([r[:5] for r in R if not isinstance(r,str)]); bad=[r for r in R if isinstance(r,str)]
        print(S,"demos",len(ds),"read",len(good),"errors",bad[:2]); print("  head max frac min/median",good[:,0].min().round(3),np.median(good[:,0]).round(3),"head min",good[:,1].min().round(3))
        print("  demos with the button past half travel before the head moves:",int((good[:,2]>.5).sum()),"; at any time:",int((good[:,3]>.5).sum()),"; largest travel frac",good[:,3].max().round(3))
