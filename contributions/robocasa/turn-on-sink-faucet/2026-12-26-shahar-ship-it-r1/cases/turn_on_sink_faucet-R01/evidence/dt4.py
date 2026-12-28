"""dt4.py OUT.json RUN [RUN ...]: result, largest lever angle, number of physics steps and end time of each run."""
import json, sys
o = {}
for run in sys.argv[2:]:
    s = json.dumps(json.load(open(run + "/run.json"))); j = json.loads(s)
    def find(x, k):
        if isinstance(x, dict):
            if k in x: return x[k]
            for v in x.values():
                r = find(v, k)
                if r is not None: return r
    o[run.rstrip("/").split("/")[-1]] = {k: find(j, k) for k in ("success", "handle_angle_max_rad", "physics_steps", "time_end_s")}
json.dump(o, open(sys.argv[1], "w"), indent=1); print(json.dumps(o))
