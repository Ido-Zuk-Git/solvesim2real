"""gen_setup.py DIFF OUT TASK:LAYOUT...   two exports (OUT/stock, OUT/fixed; hard links of sim/exports) plus the layouts and objects of other tasks, from the benchmark's dataset at the pinned revision"""
import json, os, re, shutil, subprocess, sys, urllib.request
from pathlib import Path
W = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(W / "sim/tools")); sys.dont_write_bytecode = True
from rd import *
B = "https://huggingface.co/datasets/RoboDojo-Benchmark/RoboDojo/"; REV = "7289160159f99f9a65d3dc56921b053e14676326"
get = lambda u: urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "curl"}), timeout=120).read()
diff, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(); v = version(); D = out / "dl"
tasks = [t.split(":") for t in sys.argv[3:]]; new = {}
def files(d): return [x["path"] for x in json.loads(get(B.replace("/datasets/", "/api/datasets/") + f"tree/{REV}/{d}?recursive=true")) if x["type"] == "file"]
def fetch(p):
    c = out / "dl" / p
    if not c.exists(): c.parent.mkdir(parents=True, exist_ok=True); c.write_bytes(get(B + f"resolve/{REV}/{p}"))
    return c
ref = json.loads((W / f"sim/exports/00c3d9aa9e475fac/Assets/Eval_Layout/RoboDojo/arx_x5/0/fasten_screws_0.json").read_text())
for task, n in tasks:
    p = f"Assets/Eval_Layout/RoboDojo/arx_x5/0/{task}_{n}.json"; j = json.loads(fetch(p).read_text())
    for kind in ("Rigid", "Geometry", "Articulation", "Dynamic"):
        for cat, items in j.get(kind, {}).items():
            for i in items:
                if cat == "camera_stand": continue
                for q in files(f"Assets/Object/RoboDojo/{kind}/{cat}/{i['category_idx']:05d}"): new[q] = fetch(q).read_bytes()
    for k in ("Room", "Table", "Ground", "Background"): j[k] = ref[k]        # the room of this case's layout 0: its textures are here
    new[p] = json.dumps(j).encode()
for name, d in (("stock", None), ("fixed", diff)):
    src = export(v, None, d); dst = out / name; shutil.rmtree(dst, ignore_errors=True); subprocess.run(["cp", "-al", str(src), str(dst)], check=True)
    for p, b in new.items(): t = dst / p; t.parent.mkdir(parents=True, exist_ok=True); t.unlink(missing_ok=True); t.write_bytes(b)
    print(name, src.name, len(new), "files")
