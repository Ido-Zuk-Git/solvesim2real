"""pick_survey.py's scripted grasps, aimed at several heights. usage: low_grasps.py OUT.json TASK DZ_MM FIRST_SEED SEEDS   (simulator by PYTHONPATH)
       low_grasps.py --table TREES.txt DIR: the table of low_grasps.sh"""
import json, os, statistics as S, sys
if sys.argv[1] == "--table":
    T = [l.split()[0] for l in open(sys.argv[2]) if l.strip()]; print("grasps held (median opening, mm)\n\n| object | aim, mm | " + " | ".join(T) + " |\n|" + "---|" * (len(T) + 2))
    for e in ("NutAssemblySquare", "NutAssemblyRound", "LiftPlate", "ToolHangTool", "ToolHangFrame", "ToolHangFrameGrip"):
        for z in (0, -2, -4, -6, -8, -10):
            c = []
            for t in T:
                p = "%s/%s_%s_%s.json" % (sys.argv[3], t, e, z); r = json.load(open(p)) if os.path.exists(p) else None
                c.append("%d/%d (%.0f)" % (sum(x["held"] for x in r), len(r), S.median(x["opening_mm"] for x in r)) if r else "error")
            print("| %s | %d | %s |" % (e, z, " | ".join(c)))
    sys.exit()
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pick_survey.py")).read().split("if __name__")[0])
task, dz, s0, n = sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
r = [one(task, k, dz / 1e3) for k in range(s0, s0 + n)]; json.dump(r, open(sys.argv[1], "w"), indent=1)
print("%s dz %+g mm held %d/%d, median opening %.1f mm" % (task, dz, sum(x["held"] for x in r), n, np.median([x["opening_mm"] for x in r])), flush=True)
