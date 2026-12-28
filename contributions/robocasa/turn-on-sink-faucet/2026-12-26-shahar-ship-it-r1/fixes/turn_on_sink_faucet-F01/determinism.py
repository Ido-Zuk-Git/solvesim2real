"""determinism.py [--no-mocks] OUT.jsonl K N [ENV ...]: RoboCasa's own tests/test_env_determinism.py (all three tests), the environment list cut into
N parts, part K here (the two single-environment tests run in part 0), each environment as its own test call so that one failure does not hide the next.  With ENV: only
these.  The test file is the one of the RoboCasa clone in use ($PJL_VERSION).
--no-mocks: the same test body without its patches of random / numpy.random (upstream they break the kitchen model itself: a mocked
numpy.random.uniform is written into an rgba attribute); the global generators are
seeded before each environment instead, and the kitchens
are the ten of the benchmark's target split (the other styles use a generative texture pack that is not downloaded here)."""
import importlib.util, io, json, os, sys, time, traceback, unittest, contextlib
import robocasa
plain = '--no-mocks' in sys.argv
if plain: sys.argv.remove('--no-mocks')
out, k, n, only = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:]
sp = importlib.util.spec_from_file_location("t", os.path.join(os.path.dirname(os.path.dirname(robocasa.__file__)), "tests/test_env_determinism.py"))
t = importlib.util.module_from_spec(sp); sp.loader.exec_module(t)
if plain:
    import random, numpy
    from robocasa.models.fixtures import counter
    counter.set = dict.fromkeys   # as in the scene: the sampler's list(set(xml elements)) is ordered by memory address
    t.TestEnvDeterminism.test_env_determinism = t.TestEnvDeterminism.test_env_determinism.__wrapped__
if plain:
    make = t.TestEnvDeterminism.create_env
    def create(self, config): random.seed(3); numpy.random.seed(3); return make(self, dict(config, layout_and_style_ids=[(i, i) for i in range(1, 11)]))
    t.TestEnvDeterminism.create_env = create
allenv = robocasa.ALL_KITCHEN_ENVIRONMENTS; names = sorted(allenv)
done = {json.loads(l)["test"] for l in open(out)} if os.path.exists(out) else set()
jobs = [("test_env_determinism", e) for e in (only or names[k::n])]
if k == 0 and not only: jobs += [("test_random_generative_textures", None), ("test_randomized_cameras", None)]
for test, e in jobs:
    label = f"{test}[{e}]" if e else test
    if label in done: continue
    if e: robocasa.ALL_KITCHEN_ENVIRONMENTS = {e: None}
    if e and (e in t.TestEnvDeterminism.skip_envs or e.startswith("MG_")): continue
    t0 = time.time(); res = unittest.TestResult()
    with contextlib.redirect_stdout(io.StringIO()): t.TestEnvDeterminism(test).run(res)
    bad = res.failures + res.errors
    r = dict(test=label, ok=not bad, s=round(time.time() - t0, 1), error=bad[0][1][-600:] if bad else None, robocasa=robocasa.__file__)
    open(out, "a").write(json.dumps(r) + "\n"); print(label, r["ok"], r["s"], flush=True)
