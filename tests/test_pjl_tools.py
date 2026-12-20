"""Checks of the Physicist–Judge Loop's own tools that need no agent, simulation or network: the launcher's refusal to
start a role on a fix whose review is final, and the memory check on hosts without /proc/meminfo (macOS).

    python3 -m unittest discover -s tests -v
"""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


launch = load("pjl_launch_under_test", FW / "launch.py")
common = load("pjl_common_under_test", FW / "lib" / "common.py")

VM_STAT = """Mach Virtual Memory Statistics: (page size of 16384 bytes)
Pages free:                               10000.
Pages active:                            200000.
Pages inactive:                           50000.
Pages speculative:                         4000.
Pages throttled:                              0.
Pages wired down:                         90000.
"""


class LaunchFinalReview(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.pjl = Path(self.tmp.name) / "pjl"
        (self.pjl / "fixes" / "lift-F01").mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def review(self, outcome):
        (self.pjl / "fixes" / "lift-F01" / "fix_review.md").write_text(
            f"# Fix review lift-F01\n\n## answers\n| F | answer |\n\n## outcome\n{outcome}\nreturned before: no\n")

    def test_no_review_yet(self):
        self.assertIsNone(launch.check_final("reviewer", None, "lift-F01", self.pjl))
        self.assertIsNone(launch.check_final("corrector", "lift-R01", None, self.pjl))

    def test_return_allows_both(self):
        self.review("return")
        self.assertIsNone(launch.check_final("reviewer", None, "lift-F01", self.pjl))
        self.assertIsNone(launch.check_final("corrector", "lift-R01", None, self.pjl))

    def test_final_outcomes_refuse(self):
        for outcome in ("approve", "reject"):
            self.review(outcome)
            self.assertIn("is final", launch.check_final("reviewer", None, "lift-F01", self.pjl))
            self.assertIn("is final", launch.check_final("corrector", "lift-R01", None, self.pjl))

    def test_other_roles_untouched(self):
        self.review("approve")
        self.assertIsNone(launch.check_final("judge", "lift-R01", None, self.pjl))


class MemfreeWithoutProc(unittest.TestCase):
    def test_vm_stat_fallback(self):
        done = subprocess.CompletedProcess(["vm_stat"], 0, stdout=VM_STAT, stderr="")
        with mock.patch("builtins.open", side_effect=FileNotFoundError), \
                mock.patch.object(common.subprocess, "run", return_value=done):
            self.assertEqual(common.memfree_mb(), (10000 + 50000 + 4000) * 16384 // (1024 * 1024))

    @unittest.skipUnless(sys.platform.startswith("linux"), "Linux /proc/meminfo")
    def test_linux(self):
        self.assertGreater(common.memfree_mb(), 0)


if __name__ == "__main__":
    unittest.main()
