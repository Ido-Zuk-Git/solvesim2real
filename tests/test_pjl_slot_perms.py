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
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.default = self.root / "pjl-slots"  # with the system temp directory replaced by root

    def acquire(self, slot_dir=None, umask=0o077):
        """Take and release a slot in slot_dir ($PJL_SLOT_DIR), or in the default folder."""
        old = os.umask(umask)
        try:
            with (
                mock.patch.dict(os.environ, {"PJL_SLOT_DIR": str(slot_dir or ""), "PJL_SLOTS": "1"}),
                mock.patch.object(common.tempfile, "gettempdir", return_value=str(self.root)),
            ):
                common.acquire_slot("test").close()
        finally:
            os.umask(old)

    def mode(self, path):
        return stat.S_IMODE(path.stat().st_mode)

    def test_new_folder_and_lock_are_shared(self):
        for slot_dir in (None, self.root / "chosen"):
            with self.subTest(slot_dir=slot_dir):
                self.acquire(slot_dir)
                d = slot_dir or self.default
                self.assertEqual(self.mode(d), 0o1777)
                self.assertEqual(self.mode(d / "slot_0.lock"), 0o666)

    def test_own_default_folder_is_repaired(self):
        self.default.mkdir()
        lock = self.default / "slot_0.lock"
        lock.write_text("")
        lock.chmod(0o600)
        self.default.chmod(0o700)
        self.acquire()
        self.assertEqual(self.mode(self.default), 0o1777)
        self.assertEqual(self.mode(lock), 0o666)

    def test_existing_chosen_folder_is_left_alone(self):
        d = self.root / "private"
        d.mkdir()
        lock = d / "slot_0.lock"
        lock.write_text("")
        lock.chmod(0o600)
        d.chmod(0o700)
        self.acquire(d)
        self.assertEqual(self.mode(d), 0o700)
        self.assertEqual(self.mode(lock), 0o600)

    def test_planted_files_are_refused(self):
        target = self.root / "secret"
        target.write_text("x")
        target.chmod(0o600)
        self.default.mkdir()
        lock = self.default / "slot_0.lock"
        for plant in (lambda: lock.symlink_to(target), lambda: lock.symlink_to(self.root / "absent"), lambda: os.mkfifo(lock)):
            plant()
            with self.assertRaises(common.LoopError):
                self.acquire()
            lock.unlink()
        self.assertEqual(self.mode(target), 0o600)
        self.assertFalse((self.root / "absent").exists())

    def test_fifo_with_a_reader_is_refused(self):
        self.default.mkdir()
        lock = self.default / "slot_0.lock"
        os.mkfifo(lock)
        reader = os.open(lock, os.O_RDONLY | os.O_NONBLOCK)  # with a reader, opening it for writing succeeds
        self.addCleanup(os.close, reader)
        with self.assertRaisesRegex(common.LoopError, "not a regular file"):
            self.acquire()

    def test_lock_made_by_another_process_meanwhile_is_opened(self):
        self.default.mkdir()
        lock = self.default / "slot_0.lock"
        real, calls = os.open, []

        def racing(path, flags, *mode):
            calls.append(flags)
            if len(calls) == 1:  # it is not there yet; the other process makes it right after
                try:
                    return real(path, flags, *mode)
                finally:
                    lock.write_text("")
            return real(path, flags, *mode)

        with mock.patch.object(common.os, "open", racing):
            self.acquire()
        self.assertEqual(len(calls), 3)  # not there, there already, opened

    def test_other_errors_are_raised(self):
        self.default.mkdir()
        (self.default / "slot_0.lock").mkdir()
        with self.assertRaises(IsADirectoryError):
            self.acquire()

    def test_mode_of_a_hard_linked_file_is_kept(self):
        target = self.root / "secret"
        target.write_text("x")
        target.chmod(0o600)
        self.default.mkdir()
        os.link(target, self.default / "slot_0.lock")
        self.acquire()
        self.assertEqual(self.mode(target), 0o600)


if __name__ == "__main__":
    unittest.main()
