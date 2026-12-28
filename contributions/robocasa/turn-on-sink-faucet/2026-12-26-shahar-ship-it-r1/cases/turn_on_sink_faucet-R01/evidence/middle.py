"""middle.py --seed K ...: the middle third of both seed sets as one scene for flip.py.  K 0-17 = scene seed 18+K; K 18-27 = variant
spawn seed K-8 (10-19).  All other arguments go to sim/tools/run.py unchanged."""
import subprocess, sys
a = sys.argv[1:]; i = a.index("--seed") + 1; k = int(a[i])
if not 0 <= k <= 27: sys.exit("K must be 0-27")
a[i] = str(18 + k if k < 18 else k - 8)
sys.exit(subprocess.run([sys.executable, "sim/tools/run.py", *a, *([] if k < 18 else ["--variant", "spawn"])]).returncode)
