"""Regression tests for suite.py cache key: changes to suite.py or lib/suite_plugin.py invalidate it."""

import importlib.util
import shutil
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


suite = load("pjl_suite_cache_under_test", FW / "suite.py")


class SuiteCacheKey(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pjl = Path(self.tmp.name) / "pjl"
        (self.pjl / "lib").mkdir(parents=True)
        shutil.copy(FW / "suite.py", self.pjl / "suite.py")
        shutil.copy(FW / "lib" / "suite_plugin.py", self.pjl / "lib" / "suite_plugin.py")
        self.args = ("tree123", "/usr/bin/python3", [], "-q", "Python 3, []\n")

    def key(self, **kw):
        return suite.cache_key(*self.args, **kw)

    def test_plugin_change_changes_key(self):
        k0 = self.key(root=self.pjl)
        self.assertEqual(self.key(root=self.pjl), k0)
        with (self.pjl / "lib" / "suite_plugin.py").open("a") as f:
            f.write("\n# changed\n")
        k1 = self.key(root=self.pjl)
        self.assertNotEqual(k1, k0)

    def test_suite_change_changes_key(self):
        k0 = self.key(root=self.pjl)
        with (self.pjl / "suite.py").open("a") as f:
            f.write("\n# changed\n")
        self.assertNotEqual(self.key(root=self.pjl), k0)

    def test_inputs_change_key(self):
        k0 = self.key(root=self.pjl)
        self.assertNotEqual(suite.cache_key("other", *self.args[1:], root=self.pjl), k0)
        self.assertNotEqual(suite.cache_key(*self.args[:3], "-q --fresh", *self.args[4:], root=self.pjl), k0)

    def test_default_root_is_pjl(self):
        with mock.patch.object(suite, "PJL", self.pjl):
            self.assertEqual(self.key(), self.key(root=self.pjl))


if __name__ == "__main__":
    unittest.main()
