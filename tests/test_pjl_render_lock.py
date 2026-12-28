"""Issue #95: render.py creates a missing $PJL_LOCK_DIR parent before opening its lock file."""

import importlib.util
import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"


def load_with_lock_dir(lock_dir):
    spec = importlib.util.spec_from_file_location("pjl_render_lock_under_test", FW / "render.py")
    mod = importlib.util.module_from_spec(spec)
    with mock.patch.dict(os.environ, {"PJL_LOCK_DIR": str(lock_dir)}):
        spec.loader.exec_module(mod)
    return mod


class RenderLockDir(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_parent_creates_missing_lock_dir(self):
        lock_dir = self.root / "missing" / "nested"
        render = load_with_lock_dir(lock_dir)
        self.assertEqual(render.LOCK, lock_dir / "pjl-render.lock")
        fake_common = SimpleNamespace(memfree_mb=lambda: 999999)
        with (
            mock.patch.object(render, "_common", return_value=fake_common),
            mock.patch.object(render.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run,
        ):
            rc = render.parent(["page.html", "--out", "out"])
        self.assertEqual(rc, 0)
        self.assertTrue(lock_dir.is_dir())
        self.assertTrue((lock_dir / "pjl-render.lock").is_file())
        self.assertEqual(run.call_count, 1)
        argv = run.call_args.args[0]
        self.assertEqual(argv[0], str(render.HERE / "capped.sh"))
        self.assertIn("page.html", argv)

    def test_existing_lock_dir_still_works(self):
        lock_dir = self.root / "existing"
        lock_dir.mkdir()
        render = load_with_lock_dir(lock_dir)
        fake_common = SimpleNamespace(memfree_mb=lambda: 999999)
        with (
            mock.patch.object(render, "_common", return_value=fake_common),
            mock.patch.object(render.subprocess, "run", return_value=SimpleNamespace(returncode=3)),
        ):
            rc = render.parent(["page.html", "--out", "out"])
        self.assertEqual(rc, 3)
        self.assertTrue(render.LOCK.is_file())

    def test_unusable_lock_dir_returns_clean_error(self):
        blocker = self.root / "not-a-dir"
        blocker.write_text("x")
        render = load_with_lock_dir(blocker / "sub")
        fake_common = SimpleNamespace(memfree_mb=lambda: 999999)
        err = io.StringIO()
        with (
            mock.patch.object(render, "_common", return_value=fake_common),
            mock.patch.object(render.subprocess, "run") as run,
            redirect_stderr(err),
        ):
            rc = render.parent(["page.html", "--out", "out"])
        self.assertEqual(rc, 1)
        self.assertIn("cannot create or open lock file", err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
