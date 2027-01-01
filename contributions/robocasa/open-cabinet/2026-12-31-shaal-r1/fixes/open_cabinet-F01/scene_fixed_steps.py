"""The case's scene (cases/open_cabinet/run.py, unchanged) with the early end at success switched off, so that both sides simulate the same
number of steps; times env.step only. usage: scene_fixed_steps.py OUTDIR SEED [pretrain]     (trees by PYTHONPATH)"""
import importlib.util, json, os, sys, time, resource
sp = importlib.util.spec_from_file_location("scene", "cases/open_cabinet/run.py"); S = importlib.util.module_from_spec(sp); sp.loader.exec_module(S)
make, T = S.make_env, [0.0]
def make_env(*a):
    env = make(*a); step = env.step; env._check_success = lambda: False
    def timed(x):
        t = time.perf_counter(); r = step(x); T[0] += time.perf_counter() - t; return r
    env.step = timed; return env
S.make_env = make_env
r = S.run_episode(int(sys.argv[2]), variant=(sys.argv[3:] + [None])[0])
o = dict(wall_s=T[0], steps=r["physics_steps"], state_hash=r["state_hash"], peak_rss_mb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1048576 if sys.platform == "darwin" else 1024))
json.dump(o, open(sys.argv[1] + "/run.json", "w")); print(json.dumps(o))
