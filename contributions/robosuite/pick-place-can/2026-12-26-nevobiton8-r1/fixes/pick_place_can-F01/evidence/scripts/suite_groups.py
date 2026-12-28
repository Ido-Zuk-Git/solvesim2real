"""suite_groups.py REPO REV REV0 PY OUT.json [GROUP=8]: pjl/suite.py --against on the whole upstream suite, in groups of GROUP tests,
one process after the other. The suite as one process needs more memory than this container has (it grows about 150 MB per test)."""
import collections, json, os, re, subprocess, sys
repo, rev, rev0, py, out = sys.argv[1:6]; n = int(sys.argv[6]) if len(sys.argv) > 6 else 8
ids = []
for d in sorted(x for x in os.listdir(repo + "/tests") if x.startswith("test_")):       # folder by folder
    ids += [l for l in subprocess.run([py, "-m", "pytest", "--collect-only", "-q", "tests/" + d], cwd=repo, text=True, capture_output=True,
            env={**os.environ, "PYTHONPATH": os.path.abspath(repo)}).stdout.splitlines() if "::" in l]
big = [i for i in ids if "test_environments" in i or "test_renderers" in i or "GR1" in i]      # these build many environments in one test
rest = [i for i in ids if i not in big]
groups = [[i] for i in big] + [rest[k:k + n] for k in range(0, len(rest), n)]
tot, rows = {"before": collections.Counter(), "after": collections.Counter()}, []
for g in groups:
    r = subprocess.run([sys.executable, "pjl/suite.py", "--repo", repo, "--rev", rev, "--against", rev0, "--py", py, "--tests", *g], text=True, capture_output=True)
    line = [l for l in r.stdout.splitlines() if l.startswith("{")]
    d = json.loads(line[-1]) if line else {"error": r.stderr[-400:]}
    rows.append(dict(tests=g, exit=r.returncode, result=d))
    tot["after"].update(d.get("counts", {})); tot["before"].update(d.get("against", {}).get("counts", {}))
    json.dump(dict(total={k: dict(v) for k, v in tot.items()}, collected=len(ids), groups=rows), open(out, "w"), indent=1)
    print(r.returncode, len(g), d.get("counts"), d.get("against", {}).get("counts"), d.get("changed"), d.get("hung"), d.get("error", ""), flush=True)
print("collected", len(ids), "before", dict(tot["before"]), "after", dict(tot["after"]), "changed", [c for x in rows for c in x["result"].get("changed", [])], "hung", [c for x in rows for c in x["result"].get("hung", [])])
