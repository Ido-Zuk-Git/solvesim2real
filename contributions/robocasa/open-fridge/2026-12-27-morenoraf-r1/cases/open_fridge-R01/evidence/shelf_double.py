"""shelf_double.py MODEL.xml OUT.txt: share of the fridge_door's solid-block volume that comes from blocks listed twice (Refrigerator055, scene B)."""
import sys, xml.etree.ElementTree as ET
b=[x for x in ET.parse(sys.argv[1]).iter("body") if x.get("name")=="fridge_door"][0]
seen=set(); tot=dup=0; n=0
for g in b.iter("geom"):
    if g.get("class")!="collision": continue
    s=[float(v) for v in g.get("size").split()]; V=8*s[0]*s[1]*s[2]; tot+=V
    k=(g.get("pos"),g.get("size"))
    if k in seen: dup+=V; n+=1
    seen.add(k)
t=f"blocks listed twice: {n}; volume in file {tot:.4f} m3, repeated {dup:.4f} m3, share {dup/tot:.3f}; of 104.2 kg: {104.2*dup/tot:.1f} kg, without them {104.2*(1-dup/tot):.1f} kg\n"
open(sys.argv[2],"w").write(t); print(t)
