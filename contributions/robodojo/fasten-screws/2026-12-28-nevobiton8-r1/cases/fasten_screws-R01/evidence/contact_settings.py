"""Contact settings written in every nut and bolt file of the task.  usage: contact_settings.py EXPORT"""
import glob, sys
from pxr import Usd, UsdPhysics
for f in sorted(glob.glob(sys.argv[1] + "/Assets/Object/RoboDojo/*/factory_*/*/object.usdz")):
    st = Usd.Stage.Open(f); o = []
    for p in Usd.PrimRange(st.GetPseudoRoot()):
        for a in p.GetAttributes():
            n = a.GetName()
            if a.HasAuthoredValue() and (n.endswith("contactOffset") or n.endswith("olverPositionIterationCount")): o.append(f"{p.GetPath()} {n.split(':')[1]} = {a.Get():g}" + ("" if n.startswith("physxCollision") else f" ({n.split(':')[0]}; articulation root: {p.HasAPI(UsdPhysics.ArticulationRootAPI)}, rigid body: {p.HasAPI(UsdPhysics.RigidBodyAPI)})"))
    print("/".join(f.split("/")[-4:-1]) + ": " + "; ".join(o))
