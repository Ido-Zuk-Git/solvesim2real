# per seed: success, door_norm_min, door_norm_end, state hash changed vs as_is, for every side under DIR/scene/
import json, sys, glob, os
d = sys.argv[1]
sides = sorted(os.listdir(f"{d}/scene"))
seeds = sorted({int(os.path.basename(p).split("_")[0][4:]) for p in glob.glob(f"{d}/scene/*/seed*_0")})
print("seed " + " ".join(f"{s:>24}" for s in sides))
for k in seeds:
    row = []; ha = None
    for s in sides:
        try:
            r = json.load(open(f"{d}/scene/{s}/seed{k}_0/run.json"))
        except FileNotFoundError:
            row.append(f"{'-':>24}"); continue
        m = r["scene_metrics"]; h = r["state_hash"]
        if s == "as_is": ha = h
        row.append(f"{m['success']} min{m['door_norm_min']:.3f} end{m['door_norm_end']:.3f}{'' if h != ha else ' ='}".rjust(24))
    print(f"{k:4d} " + " ".join(row))
