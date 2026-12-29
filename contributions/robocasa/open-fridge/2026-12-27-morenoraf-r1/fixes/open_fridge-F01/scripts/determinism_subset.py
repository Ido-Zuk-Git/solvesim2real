"""determinism_subset.py TESTS_DIR TASK ...: TESTS_DIR first; (PYTHONPATH=<export>) upstream's test_env_determinism on the given tasks,
without its mocks of random and numpy.random: with them no kitchen loads at the pinned commit (invalid rgba), with or without the fix."""
import sys, unittest
import robocasa
robocasa.ALL_KITCHEN_ENVIRONMENTS = list(sys.argv[2:])
sys.path.insert(0, sys.argv[1])
import test_env_determinism as t
t.TestEnvDeterminism.test_env_determinism = t.TestEnvDeterminism.test_env_determinism.__wrapped__
s = unittest.TestSuite([t.TestEnvDeterminism("test_env_determinism")])
r = unittest.TextTestRunner(verbosity=1).run(s); print("TASKS", len(sys.argv) - 2, "OK" if r.wasSuccessful() else "FAILED")
