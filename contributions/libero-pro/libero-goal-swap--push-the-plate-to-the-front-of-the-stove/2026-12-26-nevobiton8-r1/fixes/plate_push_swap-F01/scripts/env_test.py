"""env_test.py REPO TEST ENV : upstream's test TEST (all_environments | env_determinism) of REPO on the environment ENV only.
The test itself is unchanged; only the list it loops over is cut to ENV, because the whole loop does not fit this machine's memory."""
import importlib.util, os, sys
repo, test, env = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]; sys.path.insert(0, repo)
import robosuite
assert robosuite.__file__.startswith(repo)
if env == "list": print(*sorted(robosuite.ALL_ENVIRONMENTS)); sys.exit()
robosuite.ALL_ENVIRONMENTS = [env]
s = importlib.util.spec_from_file_location("t", f"{repo}/tests/test_environments/test_{test}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
getattr(m, {"all_environments": "test_all_environments", "env_determinism": "test_environment_determinism"}[test])()
