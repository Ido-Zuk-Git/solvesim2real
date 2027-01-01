"""survey.py OUT.json [LIMIT]: every downloaded object model of every category, built by the imported robocasa's own MJCFObject with the
category's own arguments and compiled alone. Per model: compiled mass, volume of the mass-carrying (collision) pieces, volume enclosed by the
visible mesh and its share of open edges, area, size; mass_all, inertia_all: after a save with MuJoCo's own XML writer and a restore. Run: sim/tools/pyrun.sh survey.py OUT.json (PYTHONPATH decides which robocasa).
Four processes ($PJL_SLOTS). LIMIT: only the first LIMIT models. REG=<registry>: only that registry. ONLY=<model,model>: only those."""
import json, os, sys, tempfile, xml.etree.ElementTree as ET
from multiprocessing import get_context
import numpy as np, mujoco
import robocasa
from robocasa.models.objects.kitchen_object_utils import OBJ_CATEGORIES
from robocasa.models.objects.objects import MJCFObject

def mesh(m, i):
    v = m.mesh_vert[m.mesh_vertadr[i]:][:m.mesh_vertnum[i]].astype(float); f = m.mesh_face[m.mesh_faceadr[i]:][:m.mesh_facenum[i]]
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; n = np.cross(b - a, c - a)
    _, k = np.unique(np.round(v, 6), axis=0, return_inverse=True); k = k.reshape(-1)[f]
    e = np.sort(np.concatenate([k[:, [0, 1]], k[:, [1, 2]], k[:, [2, 0]]]), axis=1); cnt = np.unique(e[:, 0] * (k.max() + 1) + e[:, 1], return_counts=True)[1]
    return abs(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) / 6, np.linalg.norm(n, axis=1).sum() / 2, float((cnt == 1).sum() / len(cnt)), len(f)

def one(job):
    cat, reg, p = job; oc = OBJ_CATEGORIES[cat][reg]
    try:
        o = MJCFObject(name="o", mjcf_path=p, **oc.get_mjcf_kwargs())
        r = ET.Element("mujoco"); ET.SubElement(r, "compiler", inertiagrouprange="0 0", angle="radian", autolimits="true")
        for t in ("default", "asset"):
            r.extend(o.root.findall(t))
        ET.SubElement(r, "worldbody").append(o.get_obj())
        m = mujoco.MjModel.from_xml_string(ET.tostring(r, encoding="unicode"))
        with tempfile.NamedTemporaryFile(suffix=".xml") as t: mujoco.mj_saveLastXML(t.name, m); ma = mujoco.MjModel.from_xml_string(open(t.name).read())  # save and restore
    except Exception as e:
        return [cat, reg, p.split("/")[-2], repr(e)[:200]]
    vv = area = op = 0.0; nf = 0
    for g in range(m.ngeom):
        if m.geom_type[g] == 7 and m.geom_group[g] == 1:
            a, b, q, n = mesh(m, m.geom_dataid[g]); vv += a; area += b; op += q * n; nf += n
    mass = float(m.body_mass.sum())
    return dict(cat=cat, reg=reg, model=p.split("/")[-2], density=float(oc.density), mass=mass, mass_all=float(ma.body_mass.sum()), inertia_all=ma.body_inertia.tolist(), col_cm3=1e6 * mass / float(oc.density), vis_cm3=vv * 1e6,
        area_cm2=area * 1e4, open_edges=op / max(nf, 1), size_mm=[round(float(s) * 1e3) for s in o.size], body=m.body_mass.tolist(), inertia=m.body_inertia.tolist())

if __name__ == "__main__":
    jobs = [(c, r, p) for c, regs in OBJ_CATEGORIES.items() for r, oc in regs.items() if r in os.environ.get("REG", r) for p in oc.mjcf_paths if not os.environ.get("ONLY") or p.split("/")[-2] in os.environ["ONLY"].split(",")][: int(sys.argv[2]) if len(sys.argv) > 2 else None]
    with get_context("fork").Pool(int(os.environ.get("PJL_SLOTS", 4))) as pool: res = pool.map(one, jobs, chunksize=8)
    out = [r for r in res if isinstance(r, dict)]; bad = [r for r in res if isinstance(r, list)]
    json.dump(dict(robocasa=robocasa.__file__, models=out, failed=bad), open(sys.argv[1], "w"), indent=0)
    print(len(out), "models,", len(bad), "failed", bad[:5])
