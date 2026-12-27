"""env_tests.py TREE PY OUT.json: upstream's test_all_environments and test_environment_determinism, one environment and one robot per
process (one process for all of them needs more than 2.3 GB). The test's source is used as it is, with its robot tuple and
robosuite.ALL_ENVIRONMENTS narrowed. The determinism test holds two environments at once: it runs here without camera images,
which it does not look at."""
import json, os, subprocess, sys
tree, py, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
env = {**os.environ, "PYTHONPATH": tree, "MUJOCO_GL": "egl"}
run = lambda code: subprocess.run([py, "-c", code], cwd=tree, env=env, text=True, capture_output=True)
names = json.loads(run("import robosuite,json;print(json.dumps(sorted(robosuite.ALL_ENVIRONMENTS)))").stdout.splitlines()[-1])
ALL = '("Panda", "Sawyer", "Baxter", "GR1")'
res = {}
for mod, fn in (("test_all_environments", "test_all_environments"), ("test_env_determinism", "test_environment_determinism")):
    src = open(f"{tree}/tests/test_environments/{mod}.py").read()
    assert src.count(ALL) == 1
    if "determinism" in mod:
        for a, b in (("has_offscreen_renderer=True", "has_offscreen_renderer=False"), ("use_camera_obs=True", "use_camera_obs=False")):
            assert src.count(a) == 2
            src = src.replace(a, b)
    for n in names:
        for r in ("Panda", "Sawyer", "Baxter", "GR1"):
            if ("TwoArm" in n and r == "GR1") or ("Humanoid" in n and r != "GR1") or ("TwoArm" not in n and "Humanoid" not in n and r in ("Baxter", "GR1")):
                continue                                                        # the test skips these itself
            code = src.replace(ALL, f'("{r}",)').split('if __name__')[0] + f"\nsuite.ALL_ENVIRONMENTS = ['{n}']\n{fn}()\n"
            p = run(code)
            res[f"{mod}[{n}-{r}]"] = "passed" if p.returncode == 0 else f"exit {p.returncode}: {(p.stderr.strip().splitlines() or [''])[-1][:200]}"
json.dump(res, open(out, "w"), indent=1)
bad = {k: v for k, v in res.items() if v != "passed"}
print(len(res), "runs,", len(res) - len(bad), "passed", bad)
