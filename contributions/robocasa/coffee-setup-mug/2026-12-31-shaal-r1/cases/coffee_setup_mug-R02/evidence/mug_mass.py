"""mug_mass.py OUT.json: for the scene's five mugs, the volume of the visible walls and of the collision pieces (closed meshes, sum of
signed tetrahedra) and the mass each density gives. Also the collision density written in each mug's own asset file."""
import json, re, sys, xml.etree.ElementTree as ET
import numpy as np

def volume(path, scale):
    V, F = [], []
    for line in open(path):
        w = line.split()
        if w[:1] == ["v"]: V.append([float(x) for x in w[1:4]])
        if w[:1] == ["f"]:
            i = [int(x.split("/")[0]) - 1 for x in w[1:]]; F += [(i[0], i[k], i[k + 1]) for k in range(1, len(i) - 1)]
    V = np.array(V) * scale; a, b, c = (V[np.array(F)[:, k]] for k in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2
    return abs(np.einsum("ij,ij->i", a, np.cross(b, c)).sum()) / 6, area, np.ptp(V, axis=0)

out = {}
for n in (4, 5, 7, 8, 9):
    d = f"sim/assets/objects/objaverse/mug/mug_{n}/"; root = ET.parse(d + "model.xml").getroot(); vis = col = area = 0.0; size = None
    for e in root.iter("mesh"):
        v, a, s = volume(d + e.get("file"), np.array([float(x) for x in e.get("scale").split()]))
        if "collision" in e.get("file"): col += v
        else: vis += v; area += a; size = s
    own = float(re.search(r'<geom group="0"[^>]*density="([\d.]+)"', open(d + "model.xml").read()).group(1))
    out[f"mug_{n}"] = dict(size_mm=[round(float(x) * 1e3) for x in size], wall_mm=round(2e3 * vis / area, 1), visible_cm3=round(vis * 1e6, 1), collision_cm3=round(col * 1e6, 1),
        simulated_g=round(col * 1e5, 1), ceramic_g=round(vis * 2.4e6), ratio=round(vis * 24 / col, 1), density_if_visible=round(100 * col / vis), asset_file_density=own, asset_file_mass_g=round(col * own * 1e3))
    print(f"mug_{n}", out[f"mug_{n}"])
json.dump(out, open(sys.argv[1], "w"), indent=1)
