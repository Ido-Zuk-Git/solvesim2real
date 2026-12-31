"""replay_stats.py AS_IS CHANGE FORCE_UP FORCE_DOWN (.jsonl): per start, bow grasps held, outcomes changed against as is, and one-sided exact
tests: (a) held lost/gained, two-sided McNemar; (b) 'the change alters this grasp' against 'the force change alters it'"""
import json, sys
from math import comb
key = lambda r: (r['path'], r['k'], r['t'], r['side'], r['obj'], r['S'])
A, *O = [{key(r): r['held'] for r in map(json.loads, open(f))} for f in sys.argv[1:]]; N = [f.split('/')[-1][:-6] for f in sys.argv[2:]]
for S in (1, 2):
    K = [k for k in A if k[5] == S and all(k in o for o in O)]; print(f"start {S}: {len(K)} grasps, held as is {sum(A[k] for k in K)}")
    for n, o in zip(N, O):
        a = sum(A[k] and not o[k] for k in K); b = sum(o[k] and not A[k] for k in K); m = a + b
        p = min(1, 2 * sum(comb(m, i) for i in range(min(a, b) + 1)) / 2**m) if m else 1
        print(f"  {n}: held {sum(o[k] for k in K)}, changed {m} (lost {a}, gained {b}), p = {p:.2g}")
    for n, o in list(zip(N, O))[1:]:
        b = sum((O[0][k] != A[k]) and o[k] == A[k] for k in K); c = sum((o[k] != A[k]) and O[0][k] == A[k] for k in K); m = b + c
        print(f"  changed only by {N[0]} {b}, only by {n} {c}: one-sided p = {sum(comb(m, i) for i in range(b, m + 1)) / 2**m:.2g}")
