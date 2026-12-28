"""Issue #90: render.py removes stale generated tiles (page_*.png, el_*.png) before capturing, keeping other files."""

import base64
import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class FakeChrome:
    def __init__(self, exe, profile):
        self.events = []
        self.session = None

    def call(self, method, params=None, timeout=60, session=True):
        if method == "Target.createTarget":
            return {"targetId": "t"}
        if method == "Target.attachToTarget":
            return {"sessionId": "s"}
        if method == "Page.captureScreenshot":
            return {"data": base64.b64encode(b"fresh-png").decode()}
        return {}

    def wait_event(self, name, timeout=60):
        return {}

    def js(self, expr):
        if "document.documentElement.scrollWidth" in expr:
            return {"w": 1100, "h": 100}
        return 1

    def close(self):
        pass


class RenderStaleTiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.out = self.root / "out"
        self.out.mkdir()
        self.page = self.root / "page.html"
        self.page.write_text("<html><body>hi</body></html>")
        self.render = load("pjl_render_tiles_under_test", FW / "render.py")

    def tearDown(self):
        self.tmp.cleanup()

    def test_clear_output_removes_only_generated_tiles(self):
        for name in ("page_01.png", "page_02.png", "page_t1_03.png", "el_01_fig_a.png", "keep.txt", "notes.png"):
            (self.out / name).write_text("old")
        (self.out / "subdir").mkdir()
        removed = self.render.clear_output(self.out)
        self.assertEqual(removed, 4)
        self.assertFalse((self.out / "page_01.png").exists())
        self.assertFalse((self.out / "page_02.png").exists())
        self.assertFalse((self.out / "page_t1_03.png").exists())
        self.assertFalse((self.out / "el_01_fig_a.png").exists())
        self.assertTrue((self.out / "keep.txt").exists())
        self.assertTrue((self.out / "notes.png").exists())
        self.assertTrue((self.out / "subdir").is_dir())

    def test_main_removes_stale_page_and_element_tiles(self):
        (self.out / "page_01.png").write_text("old-page-1")
        (self.out / "page_02.png").write_text("old-page-2")
        (self.out / "page_03.png").write_text("old-page-3")
        (self.out / "el_01_fig_x.png").write_text("old-el")
        (self.out / "keep.txt").write_text("keep")
        (self.out / "unrelated.png").write_text("keep-png")
        buf = io.StringIO()
        with (
            mock.patch.dict(os.environ, {"PJL_RENDER_CHILD": "1"}),
            mock.patch.object(self.render, "Chrome", FakeChrome),
            mock.patch.object(self.render, "find_chrome", return_value="/fake/chrome"),
            mock.patch.object(self.render.time, "sleep", return_value=None),
            redirect_stdout(buf),
        ):
            self.render.main([str(self.page), "--out", str(self.out)])
        summary = json.loads(buf.getvalue())
        self.assertEqual(summary["files"], ["page_01.png"])
        self.assertEqual((self.out / "page_01.png").read_bytes(), b"fresh-png")
        self.assertFalse((self.out / "page_02.png").exists())
        self.assertFalse((self.out / "page_03.png").exists())
        self.assertFalse((self.out / "el_01_fig_x.png").exists())
        self.assertEqual((self.out / "keep.txt").read_text(), "keep")
        self.assertEqual((self.out / "unrelated.png").read_text(), "keep-png")


if __name__ == "__main__":
    unittest.main()
