"""Regression tests for common.acquire_slot permissions under a restrictive umask."""
import importlib.util
import os
import stat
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


common = load("pjl_common_slot_perms_under_test", FW / "lib" / "common.py")


@unittest.skipUnless(os.name == "posix", "POSIX permissions and flock")
class SlotPermissions(unittest.TestCase):
    def acquire(self, slot_dir, umask):
        env = {"PJL_SLOT_DIR": str(slot_dir), "PJL_SLOTS": "1"}
        old = os.umask(umask)
        try:
            with mock.patch.dict(os.environ, env):
                f = common.acquire_slot("test")
                try:
                    return f
                finally:
                    f.close()
        finally:
            os.umask(old)

    def test_umask_077_lock_and_dir_are_shared(self):
        with tempfile.TemporaryDirectory() as t:
            slot_dir = Path(t) / "pjl-slots"
            self.acquire(slot_dir, 0o077)
            d = os.stat(slot_dir)
            f = os.stat(slot_dir / "slot_0.lock")
            self.assertEqual(stat.S_IMODE(d.st_mode) & 0o777, 0o777)
            self.assertEqual(stat.S_IMODE(f.st_mode) & 0o777, 0o666)
            self.assertEqual(stat.S_IMODE(f.st_mode) & 0o066, 0o066)

    def test_existing_restrictive_files_are_fixed(self):
        with tempfile.TemporaryDirectory() as t:
            slot_dir = Path(t) / "pjl-slots"
            slot_dir.mkdir()
            lock = slot_dir / "slot_0.lock"
            lock.write_text("")
            slot_dir.chmod(0o1700)
            lock.chmod(0o600)
            with mock.patch.dict(os.environ, {"PJL_SLOT_DIR": str(slot_dir), "PJL_SLOTS": "1"}):
                old = os.umask(0o077)
                try:
                    f = common.acquire_slot("test")
                    f.close()
                finally:
                    os.umask(old)
            self.assertEqual(stat.S_IMODE(os.stat(slot_dir).st_mode) & 0o777, 0o777)
            self.assertEqual(stat.S_IMODE(os.stat(slot_dir).st_mode) & 0o1000, 0o1000)
            self.assertEqual(stat.S_IMODE(os.stat(lock).st_mode) & 0o777, 0o666)


if __name__ == "__main__":
    unittest.main()
