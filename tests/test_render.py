"""render.py against a stand-in browser: a small program that speaks the same protocol over the same two pipes, so the
real client, command line and file writing are tested without a browser."""

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"
spec = importlib.util.spec_from_file_location("pjl_render_with_fake_browser", FW / "render.py")
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)

# Answers each command, writes it to $FAKE_LOG, and acts as $FAKE_MODE says.  A "screenshot" is the clip it was asked for.
FAKE_BROWSER = """
import base64, json, os, sys
mode, log, buf = os.environ.get("FAKE_MODE", ""), open(os.environ["FAKE_LOG"], "a"), b""
if mode == "exits":
    sys.exit(1)
def send(**m):
    os.write(4, json.dumps(m).encode() + b"\\0")
EVENTS = [
    ("Runtime.exceptionThrown", {"exceptionDetails": {"text": "Uncaught boom"}}),
    ("Runtime.consoleAPICalled", {"type": "error", "args": [{"value": "bad"}, {"description": "Error: x"}]}),
    ("Runtime.consoleAPICalled", {"type": "log", "args": [{"value": "chatter"}]}),
    ("Log.entryAdded", {"entry": {"level": "error", "text": "net::ERR_NAME_NOT_RESOLVED", "url": "http://e.org/a"}}),
    ("Log.entryAdded", {"entry": {"level": "error", "text": "blocked"}}),
    ("Log.entryAdded", {"entry": {"level": "info", "text": "fine"}}),
]
while True:
    while b"\\0" not in buf:
        d = os.read(3, 65536)
        if not d:
            sys.exit(0)
        buf += d
    raw, buf = buf.split(b"\\0", 1)
    m = json.loads(raw)
    log.write(raw.decode() + "\\n")
    log.flush()
    method, p, result = m["method"], m["params"], {}
    if method == "Target.createTarget":
        result = {"targetId": "T"}
    elif method == "Target.attachToTarget":
        result = {"sessionId": "S"}
    elif method == "Page.navigate":
        send(method="Page.loadEventFired", params={})
        if mode == "noisy":
            for name, params in EVENTS:
                send(method=name, params=params)
        if mode == "refuses":
            send(id=m["id"], error={"message": "no such page"})
            continue
    elif method == "Runtime.evaluate":
        e, value = p["expression"], 1
        if mode == "throws":
            result = {"exceptionDetails": {"text": "SyntaxError"}}
        else:
            if "scrollWidth" in e:
                value = {"w": 1100, "h": 3500}
            elif "getBoundingClientRect" in e:
                value = [{"tag": "figure", "id": "fig 1", "x": 5, "y": 10, "w": 2000, "h": 9000},
                         {"tag": "svg", "id": "", "x": 0, "y": 0, "w": 20, "h": 30}]
            result = {"result": {"value": value}}
    elif method == "Page.captureScreenshot":
        result = {"data": base64.b64encode(json.dumps(p["clip"]).encode()).decode()}
    send(id=m["id"], result=result)
    if method == "Browser.close":
        break
"""


class Page(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="pjl-render-test-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.page, self.out, self.log = self.tmp / "page.html", self.tmp / "out", self.tmp / "log"
        self.page.write_text("<p>hi</p>")
        browser = self.tmp / "browser"
        browser.write_text(f"#!{sys.executable}{FAKE_BROWSER}")
        browser.chmod(0o755)
        self.env = {"PJL_RENDER_CHILD": "1", "PJL_CHROME": str(browser), "FAKE_LOG": str(self.log)}

    def render(self, *args, mode=""):
        """-> the JSON line that render.py prints"""
        out = io.StringIO()
        with (
            mock.patch.dict(os.environ, {**self.env, "FAKE_MODE": mode}),
            mock.patch.object(render.time, "sleep"),
            contextlib.redirect_stdout(out),
        ):
            render.main([str(self.page), "--out", str(self.out), *args])
        return json.loads(out.getvalue())

    def sent(self, method):
        """The parameters of each command of this name that the browser got."""
        return [m["params"] for m in map(json.loads, self.log.read_text().splitlines()) if m["method"] == method]

    def clip(self, name):
        c = json.loads((self.out / name).read_bytes())
        return c["x"], c["y"], c["width"], c["height"]

    def test_long_page_is_cut_into_tiles(self):
        got = self.render()
        self.assertEqual(got["files"], ["page_01.png", "page_02.png", "page_03.png"])
        self.assertEqual([self.clip(f) for f in got["files"]], [(0, 0, 1100, 1600), (0, 1600, 1100, 1600), (0, 3200, 1100, 300)])
        self.assertEqual((got["page_height"], got["scroll_width"], got["horizontal_overflow"]), (3500, 1100, False))
        self.assertEqual((got["console_errors"], got["failed_requests"]), ([], []))
        self.assertEqual(self.sent("Page.navigate"), [{"url": self.page.resolve().as_uri()}])
        self.assertEqual(self.sent("Emulation.setEmulatedMedia")[0]["features"][0]["value"], "light")
        self.assertFalse([e for e in self.sent("Runtime.evaluate") if "d.open = true" in e["expression"]])
        self.assertEqual(len(self.sent("Browser.close")), 1)

    def test_phone_and_dark(self):
        got = self.render("--phone", "--dark", "--open-details")
        self.assertEqual((got["width"], got["phone"], got["dark"]), (400, True, True))
        self.assertTrue(got["horizontal_overflow"])  # the page is 1100 px wide
        self.assertEqual(self.sent("Emulation.setDeviceMetricsOverride")[0]["width"], 400)
        self.assertEqual(self.sent("Emulation.setEmulatedMedia")[0]["features"][0]["value"], "dark")
        self.assertTrue([e for e in self.sent("Runtime.evaluate") if "d.open = true" in e["expression"]])

    def test_elements_at_two_times(self):
        got = self.render("--at", "0", "1.5", "--select")
        want = []
        for t in ("t0", "t1.5"):
            want += [f"page_{t}_{i:02d}.png" for i in (1, 2, 3)] + [f"el_01_figure_fig_1_{t}.png", f"el_02_svg_n2_{t}.png"]
        self.assertEqual(got["files"], want)
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), sorted(want))
        self.assertEqual(self.clip("el_01_figure_fig_1_t0.png"), (5, 10, 1100, 8000))  # not wider than the page, not endless
        scripts = [e["expression"] for e in self.sent("Runtime.evaluate")]
        self.assertEqual([t for t in ("0.0", "1.5") if any(f"const t = {t};" in s for s in scripts)], ["0.0", "1.5"])
        self.assertTrue(any(json.dumps(render.DEFAULT_SELECT) in s for s in scripts))

    def test_problems_of_the_page_are_reported(self):
        got = self.render("--select", ".eq", mode="noisy")
        self.assertEqual(got["console_errors"], ["Uncaught boom", "bad Error: x", "blocked "])
        self.assertEqual(got["failed_requests"], ["net::ERR_NAME_NOT_RESOLVED http://e.org/a"])
        self.assertIn("el_01_figure_fig_1.png", got["files"])

    def test_failures_say_what_failed(self):
        for mode, error, text in (
            ("exits", RuntimeError, "Chromium exited|Broken pipe"),
            ("refuses", RuntimeError, "Page.navigate: .*no such page"),
            ("throws", RuntimeError, "page script failed: .*SyntaxError"),
        ):
            with self.subTest(mode), self.assertRaisesRegex((error, BrokenPipeError), text):
                self.render(mode=mode)
            self.assertFalse(list(self.out.glob("*.png")))


class Client(unittest.TestCase):
    """The protocol client on its own, with a pipe that the test writes."""

    def setUp(self):
        self.ch = object.__new__(render.Chrome)
        self.ch.r, self.w = os.pipe()
        self.ch.w = os.open(os.devnull, os.O_WRONLY)
        for fd in (self.ch.r, self.w, self.ch.w):
            self.addCleanup(os.close, fd)
        self.ch.buf, self.ch.n, self.ch.events, self.ch.session = b"", 0, [], None

    def test_no_answer_is_a_timeout(self):
        with self.assertRaisesRegex(TimeoutError, "no answer from Chromium"):
            self.ch.call("Page.enable", timeout=0.01)

    def test_an_event_that_does_not_come_is_a_timeout(self):
        os.write(self.w, b'{"method": "Other"}\0')
        with self.assertRaisesRegex(TimeoutError, "Page.loadEventFired"):
            self.ch.wait_event("Page.loadEventFired", timeout=0)
        self.assertEqual(self.ch.events, [{"method": "Other"}])

    def test_a_browser_that_hangs_is_killed(self):
        self.ch.p = mock.Mock()
        self.ch.p.wait.side_effect = subprocess.TimeoutExpired("browser", 5)
        with mock.patch.object(self.ch, "call", side_effect=TimeoutError):
            self.ch.close()
        self.ch.p.kill.assert_called_once_with()


class MissingLibraries(unittest.TestCase):
    def hint(self, **run):
        with (
            mock.patch.object(render.sys, "platform", "linux"),
            mock.patch.object(render, "find_chrome", return_value="/b/browser"),
            mock.patch.object(render.subprocess, "run", **run) as ran,
        ):
            text = render.missing_libs()
        self.assertEqual(ran.call_args.args[0], ["ldd", "/b/browser"])
        self.assertIn(".render-libs/root/usr/lib", ran.call_args.kwargs["env"]["LD_LIBRARY_PATH"])
        return text

    def test_ldd_names_them(self):
        ldd = "\tlibnss3.so => not found\n\tlibc.so.6 => /lib/libc.so.6 (0x1)\n\tlibgbm.so.1 => not found\n"
        self.assertIn("`ldd` misses libnss3.so, libgbm.so.1;", self.hint(return_value=SimpleNamespace(stdout=ldd)))

    def test_else_how_to_look(self):
        for run in ({"return_value": SimpleNamespace(stdout="")}, {"side_effect": FileNotFoundError("ldd")}):
            self.assertIn("does `ldd` of the binary report missing libraries?", self.hint(**run))


class Parent(unittest.TestCase):
    """The first process: memory check, lock, then itself again under the memory cap."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="pjl-render-test-")
        self.addCleanup(tmp.cleanup)
        self.page = Path(tmp.name) / "p.html"
        self.page.write_text("x")
        self.args = [str(self.page), "--out", str(Path(tmp.name) / "out")]
        for patch in (
            mock.patch.object(render, "LOCK", Path(tmp.name) / "l.lock"),
            mock.patch.dict(os.environ, {"PJL_RENDER_CHILD": "", "PJL_MIN_FREE_MB": "500", "PJL_CAP_RENDER": "3G"}),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def start(self, free=9999, code=0):
        """-> (exit code, what it wrote to stderr, the mock that stands for subprocess.run)"""
        err = io.StringIO()
        with (
            mock.patch.object(render, "_common", return_value=SimpleNamespace(memfree_mb=lambda: free)),
            mock.patch.object(render.subprocess, "run", return_value=SimpleNamespace(returncode=code)) as run,
            contextlib.redirect_stderr(err),
            self.assertRaises(SystemExit) as e,
        ):
            render.main(self.args)
        return e.exception.code, err.getvalue(), run

    def test_starts_itself_under_the_cap(self):
        code, err, run = self.start(code=1)
        self.assertEqual((code, err), (1, ""))
        env = run.call_args.kwargs["env"]
        self.assertEqual((env["CAP"], env["PJL_RENDER_CHILD"]), ("3G", "1"))
        self.assertEqual(run.call_args.args[0][3:], self.args)

    def test_too_little_memory(self):
        code, err, run = self.start(free=499)
        self.assertEqual(code, 6)
        self.assertIn("only 499 MB available (< 500 MB)", err)
        run.assert_not_called()

    def test_killed_by_the_cap(self):
        code, err, _ = self.start(code=137)
        self.assertEqual(code, 137)
        self.assertIn("killed by the 3G memory cap", err)

    def test_waits_for_another_render(self):
        with mock.patch.object(render.fcntl, "flock", side_effect=[BlockingIOError, None]) as flock:
            code, err, run = self.start()
        self.assertEqual((code, flock.call_count, run.call_count), (0, 2, 1))
        self.assertIn("another render is running, waiting", err)

    def test_the_memory_check_is_the_shared_one(self):
        self.assertEqual(Path(render._common().__file__), FW / "lib" / "common.py")
        with (
            mock.patch("importlib.util.spec_from_file_location", return_value=None),
            self.assertRaisesRegex(ImportError, "lib/common.py"),
        ):
            render._common()


class CommandLine(unittest.TestCase):
    def test_wrong_arguments_exit_2(self):
        for args, text in (
            (["no-such.html", "--out", "o"], "no-such.html: no such file"),
            ([__file__, "--out", "o", "--width", "10"], "--width must be 200..4000"),
        ):
            r = subprocess.run([sys.executable, str(FW / "render.py"), *args], text=True, capture_output=True)
            self.assertEqual(r.returncode, 2)
            self.assertIn(text, r.stderr)


if __name__ == "__main__":
    unittest.main()
