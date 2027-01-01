"""demos.py OUT.json: joint 2 in the published human demonstrations of every seed (no simulation: the recorded joint positions)."""
import gzip
import importlib.util
import json
import sys
import xml.etree.ElementTree as ET
from concurrent.futures import ProcessPoolExecutor

import numpy as np

s = importlib.util.spec_from_file_location("mi", "cases/slide_rack/make_inputs.py")
mi = importlib.util.module_from_spec(s)
s.loader.exec_module(mi)


def one(job):
    split, seed = job
    inp = json.load(open(f"cases/slide_rack/inputs/{split}_{seed:03d}.json"))
    e = int(inp["source"].split()[-1])
    d = f"sim/demos/{split}/lerobot/extras/episode_{e:06d}/"
    root = ET.fromstring(gzip.open(d + "model.xml.gz").read())
    adr, _ = mi.joint_addresses(root)
    z = np.load(d + "states.npz")
    S = z[z.files[0]]
    q = np.stack([S[:, 1 + adr[f"robot0_joint{i}"][0]] for i in range(1, 8)], 1)
    assert np.allclose(q[0], [inp["start_qpos"][f"robot0_joint{i}"][0] for i in range(1, 8)])
    r = {j.get("name"): j.get("range") for j in root.iter("joint") if (j.get("name") or "").startswith("robot0_joint")}
    lo, hi = np.array([[float(x) for x in r[f"robot0_joint{i}"].split()] for i in range(1, 8)]).T
    m = np.minimum(q - lo, hi - q)
    dw = inp["ep_meta"]["fixture_refs"]["dishwasher"]
    k = next(k for k in adr if k.endswith("rack1_joint") and k.startswith(dw))
    x = S[:, 1 + adr[k][0]]
    b = np.abs(x - x[0])
    past = (m < 0).any(1)
    return dict(
        split=split,
        seed=seed,
        frames=len(q),
        joint2_min_rad=float(q[:, 1].min()),
        closest_joint=int(m.min(0).argmin()) + 1,
        margin_rad=float(m.min()),
        frames_past=int(past.sum()),
        frames_joint2_within_10mrad=int((q[:, 1] < lo[1] + 0.01).sum()),
        first_past=int(np.argmax(past)) if past.any() else None,
        rack_done_frame=int(np.argmax(b > 0.98 * b.max())),
    )


if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex:
        rows = list(ex.map(one, [("pretrain", i) for i in range(45)] + [("target", i) for i in range(30)]))
    p = [r for r in rows if r["frames_past"]]
    out = dict(
        demonstrations=len(rows),
        past_a_limit=len(p),
        past_before_the_rack_is_done=sum(r["first_past"] < r["rack_done_frame"] for r in p),
        past_joint_2=sum(r["joint2_min_rad"] < -1.7628 for r in rows),
        frames_joint2_within_10mrad_pct=100 * sum(r["frames_joint2_within_10mrad"] for r in rows) / sum(r["frames"] for r in rows),
        largest_overshoot_mrad=-1e3 * min(r["margin_rad"] for r in rows),
        rows=rows,
    )
    json.dump(out, open(sys.argv[1], "w"), indent=1)
    print({k: v for k, v in out.items() if k != "rows"})
    print([(r["split"], r["seed"], round(r["margin_rad"], 4)) for r in rows if not r["frames_past"]])
