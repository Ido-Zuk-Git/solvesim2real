"""suite_table.py PARTS.jsonl : totals over all parts from the kept results, changed tests"""
import json, sys
from collections import Counter
A, B, inc, ch = {}, {}, [], set()
for line in open(sys.argv[1]):
    if not line.strip(): print('a part gave no result, see the .log'); continue
    r = json.loads(line)
    B.update(json.load(open(r["file"]))["tests"]); ch |= set(r["changed"])
    if "file" in r["against"]: A.update(json.load(open(r["against"]["file"]))["tests"])
    if not r["complete"] or not r["against"]["complete"]: inc.append((r["file"], r["hung"]))
print("fix, distinct tests:", len(B), dict(Counter(B.values()))); print("incomplete parts:", inc)
print("not passed or skipped:", {t: o for t, o in B.items() if o not in ("passed", "skipped")}); print("changed:", *sorted(ch), sep="\n  ")
