"""Merge the fix with each open pull request on the same files, resolve as the PR text says, run both sides' gripper tests. usage: merge_prs.py UPSTREAM_CLONE OUTDIR PYTHON PR ..."""
import os, re, subprocess as S, sys
U, out, py = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]; os.makedirs(out, exist_ok=True)
git = lambda d, *a, **k: S.run(["git", "-C", d, "-c", "user.name=x", "-c", "user.email=x@example.com", *a], capture_output=True, text=True, **k)
X, T = "robosuite/models/assets/grippers/panda_gripper.xml", "tests/test_grippers/test_panda_gripper.py"
procs = []
for n in sys.argv[4:]:
    d = "%s/m%s" % (out, n); git(U, "worktree", "remove", "--force", d); git(U, "worktree", "add", "-q", "--detach", d, "pjl/open_cabinet-F02")
    r = git(d, "merge", "--no-edit", "pr" + n); bad = git(d, "diff", "--name-only", "--diff-filter=U").stdout.split(); how = "merges cleanly" if not bad else "conflicts in " + ", ".join(bad)
    for f in bad:
        t = open(d + "/" + f).read(); H = re.compile(r"<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n", re.S)
        if f == T:  # both add imports and tests: keep both
            def both(m):
                a, b = m.group(1), m.group(2); return a + "".join(l + "\n" for l in b.split("\n")[:-1] if not (l.startswith("import") and l + "\n" in a))
            t = H.sub(both, t)
            head = "import xml.etree.ElementTree as ET\n"; t = t.replace(head, "", t.count(head) - 1) if t.count(head) > 1 else t
        elif f == X:  # the fix's shapes, with the other's numbers
            def mine(m):
                a, b = m.group(1), m.group(2); ib = [l for l in b.split("\n") if "<inertial" in l]; ia = [l for l in a.split("\n") if "<inertial" in l]
                for p, q in zip(ia, ib): a = a.replace(p, q)
                return a.replace("1 0.05 0.0001", "1 0.005 0.0001") if n == "888" else a
            t = H.sub(mine, t)
        assert "<<<<" not in t; open(d + "/" + f, "w").write(t)
    procs.append((n, how, S.Popen([py, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_grippers"], cwd=d, env={**os.environ, "PYTHONPATH": d, "MUJOCO_GL": "disabled"}, stdout=S.PIPE, stderr=S.STDOUT, text=True)))
for n, how, p in procs:
    o = p.communicate()[0]; open("%s/m%s.txt" % (out, n), "w").write(o); print("#%s | %s | %s" % (n, how, o.strip().split("\n")[-1])); print("\n".join(l for l in o.split("\n") if l.startswith("FAILED")))
