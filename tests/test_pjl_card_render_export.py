"""Tests for issues #188 and #191 improvements in card.py, render.py, reader.py and export.py."""

import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
FW = ROOT / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


card = load("pjl_card_188_191", FW / "card.py")
render = load("pjl_render_188_191", FW / "render.py")
export = load("pjl_export_188_191", FW / "export.py")
site_build = load("site_build_188_191", ROOT / "site" / "build.py")


FAKE_BROWSER = """
import base64, json, os, sys
mode, log, buf = os.environ.get("FAKE_MODE", ""), open(os.environ["FAKE_LOG"], "a"), b""
def send(**m):
    os.write(4, json.dumps(m).encode() + b"\\0")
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
        if mode == "err_on_page" and not p["url"].endswith("contact_sheet.html"):
            send(method="Runtime.exceptionThrown", params={"exceptionDetails": {"text": "Page boom"}})
    elif method == "Runtime.evaluate":
        e, value = p["expression"], 1
        if "gridTemplateColumns" in e:
            if mode == "tall_fits":
                mode = "tall_done"
        elif "scrollWidth" in e:
            if mode == "tall_trunc":
                value = {"w": 1600, "h": 25000}
            elif mode == "tall_fits":
                value = {"w": 1600, "h": 24000}
            elif mode == "tall_done":
                value = {"w": 1600, "h": 9000}
            else:
                value = {"w": 1100, "h": 2000}
        elif "getBoundingClientRect" in e:
            value = [{"tag": "figure", "id": "fig1", "x": 0, "y": 10, "w": 400, "h": 300}]
        result = {"result": {"value": value}}
    elif method == "Page.captureScreenshot":
        result = {"data": base64.b64encode(json.dumps(p["clip"]).encode()).decode()}
    send(id=m["id"], result=result)
    if method == "Browser.close":
        break
"""


class CardOverflowAndProse(unittest.TestCase):
    def test_three_sentence_lede_with_version_line_is_not_over_limit(self):
        doc = (
            "<!doctype html><html><body><main class='pjl'>"
            "<h1>Title</h1>"
            "<p class='lede'>First sentence here. Second sentence here. Third sentence here.</p>"
            "<p class='lede'><small>slide_rack-R01 · robosuite 1.5.2 (commit 5ce6643f) · MuJoCo 3.3.1 · seed 7</small></p>"
            "<figure><svg></svg></figure>"
            "</main></body></html>"
        )
        words, run = card.text_limit(doc)
        self.assertEqual((words, run), (9, 3))
        _, _, over = card.check_explanation(doc)
        self.assertFalse(over)

    def test_unwrapped_version_line_and_metadata_classes_are_excluded(self):
        doc = (
            "<p class='eyebrow'>Case report</p>"
            "<p class='meta'>v1.5.2 · commit abcdef</p>"
            "<p class='version'>MuJoCo 3.3.1</p>"
            "<p class='lede'>One. Two. Three.</p>"
            "<p class='lede'>case-R01 · robosuite 1.5.2 · MuJoCo 3.3.1 · seed 7</p>"
            "<p class='lede'>cube_lifting-R01 · robosuite 1.5.2 · MuJoCo 3.9.0 · seed 1 · why the cube turns.</p>"
        )
        self.assertEqual(card.text_limit(doc), (3, 3))

    def test_real_four_sentence_prose_is_still_caught(self):
        for doc, want_run in (
            ("<p class='lede'>One. Two. Three. Four.</p>", 4),
            ("<p>One <small>(aside)</small>. Two. Three. Four.</p>", 4),
            ("<p>One. Two.</p><p>Three. Four.</p>", 4),
            ("<p><small>One. Two. Three. Four. Five.</small></p>", 5),
            ("<p class='lede'>One. Two. Three. Four.<br>x-R01 · sim 1 · eng 2</p>", 4),
            (
                (
                    "<p class='lede'>One. Two. Three.</p>"
                    "<p class='lede'><small>case-R01 · sim 1.5 · MuJoCo 3.9 · seed 1</small></p>"
                    "<p class='lede'><small>An episode is one run. As is means unchanged.</small></p>"
                ),
                5,
            ),
        ):
            with self.subTest(doc=doc):
                _, run = card.text_limit(doc)
                self.assertEqual(run, want_run)
                _, _, over = card.check_explanation(doc)
                self.assertTrue(over)

    def test_card_css_and_table_wrappers_prevent_horizontal_overflow(self):
        with tempfile.TemporaryDirectory() as td:
            case = Path(td) / "cases" / "s-R01"
            case.mkdir(parents=True)
            (case / "case.md").write_text(
                "## id\ns-R01\n## claim\nLong claim\n"
                "## parts\n- part_a | wrong | very/long/path/file.py:1 | kept\n"
                "## alternatives\n- alt | expected | test | refuted\n"
                "## sources\n- S1 | https://example.org/" + "a" * 160 + " | read | val\n",
                encoding="utf-8",
            )
            (case / "ruling.md").write_text("## overall\nbug\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                card.main(case)
            page = (case / "card.html").read_text(encoding="utf-8")
        self.assertIn("overflow-wrap:anywhere", page)
        self.assertIn("box-sizing:border-box", page)
        self.assertIn("grid-template-columns:minmax(0,1fr) minmax(0,1fr)", page)
        self.assertIn(".pjl-card .c-fig{margin:0;min-width:0}", page)
        self.assertIn(".pjl-card .c-scroll{overflow-x:auto;max-width:100%}", page)
        self.assertIn('<div class="c-scroll"><table class="c-table">', page)
        self.assertEqual(page.count('<div class="c-scroll"><table class="c-table">'), 2)
        self.assertIn("overflow-wrap:break-word", page)
        self.assertIn(".pjl-card .dl{display:block;white-space:pre;overflow-wrap:normal;", page)
        self.assertIn(
            ".pjl-card .expl{border:1px solid var(--bd);border-radius:6px;overflow-x:auto;max-width:100%;overflow-wrap:normal}",
            page,
        )


class RenderPlaceholdersAndContactSheet(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="pjl-render-188-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.page, self.out, self.log = self.tmp / "page.html", self.tmp / "out", self.tmp / "log"
        self.page.write_text("<html><head><title>Real Case</title></head><body><p>Clean [S1] in [0, 1].</p></body></html>")
        browser = self.tmp / "browser"
        browser.write_text(f"#!{sys.executable}{FAKE_BROWSER}")
        browser.chmod(0o755)
        self.env = {"PJL_RENDER_CHILD": "1", "PJL_CHROME": str(browser), "FAKE_LOG": str(self.log)}

    def run_render(self, *args, mode=""):
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.dict(os.environ, {**self.env, "FAKE_MODE": mode}),
            mock.patch.object(render.time, "sleep"),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            render.main([str(self.page), "--out", str(self.out), *args])
        return json.loads(out.getvalue()), err.getvalue()

    def test_find_placeholders_detects_template_sentinels_without_false_positives(self):
        template = (FW / "explanation_template.html").read_text(encoding="utf-8")
        hits = render.find_placeholders(template)
        self.assertIn("CASE-ID", hits)
        self.assertIn("<!-- example -->", hits)
        self.assertIn("<!-- /example -->", hits)

        mixed = (
            "<html><head><title>CASE-ID explanation</title>"
            "<style>.x{content:'TODO {{x}}'}</style><script>const s='FIXME';</script></head>"
            "<body><input placeholder='Enter reason'>"
            "<p>See [S1] and [E2] in [0, 1] with <math><mi>x</mi></math>.</p>"
            "<p>TODO finish {{metric_name}}, [[slot]], [INSERT figure], &lt;YOUR VALUE&gt; and TBD.</p>"
            "</body></html>"
        )
        found = render.find_placeholders(mixed)
        for want in ("CASE-ID", "TODO", "TBD", "{{metric_name}}", "[[slot]]", "[INSERT figure]", "<YOUR VALUE>"):
            self.assertIn(want, found)
        self.assertNotIn("FIXME", found)
        self.assertNotIn("Enter reason", found)

        clean = (
            "<html><head><title>lift-R01</title></head><body>"
            "<p>Normal physics [S1], range [0, 2], matrix [[0, 0, 1]] and [[1, 2], [3, 4]].</p>"
            "<pre>TODO: upstream comment\n[[0, 0, 1]]</pre>"
            "<p>Code token <code>TODO</code> and <code>[[slot]]</code> ignored.</p>"
            "</body></html>"
        )
        self.assertEqual(render.find_placeholders(clean), [])

    def test_render_warns_on_unfilled_placeholders(self):
        self.page.write_text("<html><head><title>CASE-ID explanation</title></head><body><p>TODO check</p></body></html>")
        got, err = self.run_render()
        self.assertEqual(got["unfilled_placeholders"], ["CASE-ID", "TODO"])
        self.assertIn("unfilled template placeholder(s)", err)
        self.assertIn("CASE-ID, TODO", err)

    def test_render_clean_page_has_no_placeholder_warning(self):
        got, err = self.run_render()
        self.assertEqual(got["unfilled_placeholders"], [])
        self.assertEqual(err, "")
        self.assertNotIn("contact_sheet", got)

    def test_contact_sheet_flag_writes_labeled_sheet_and_cleans_stale_sheet(self):
        got, _ = self.run_render("--select", "--contact-sheet", mode="err_on_page")
        self.assertEqual(got["contact_sheet"], "contact_sheet.png")
        self.assertTrue((self.out / "contact_sheet.png").is_file())
        self.assertEqual(got["console_errors"], ["Page boom"])
        clip = json.loads((self.out / "contact_sheet.png").read_bytes())
        self.assertEqual((clip["x"], clip["y"], clip["width"]), (0, 0, render.SHEET_WIDTH))

        # Running again without --contact-sheet removes stale contact_sheet.png
        got2, _ = self.run_render()
        self.assertNotIn("contact_sheet", got2)
        self.assertFalse((self.out / "contact_sheet.png").exists())

    def test_contact_sheet_html_includes_labels_and_mode_badges(self):
        html_doc = render.contact_sheet_html(
            self.page,
            self.out,
            ["page_01.png"],
            {"width": 400, "phone": True, "dark": True, "page_height": 1200, "scroll_width": 450, "horizontal_overflow": True},
        )
        for token in (
            "page.html",
            "400px (phone)",
            "dark",
            "1 image",
            "horizontal overflow",
            "page_01.png",
            "max-width:100%;width:auto;height:auto;margin:0 auto",
        ):
            self.assertIn(token, html_doc)

    def test_tall_contact_sheet_scales_columns_and_warns_if_still_truncated(self):
        # Tall sheet that fits once grid columns expand: no truncation warning or flag
        got_fit, err_fit = self.run_render("--at", "0", "1", "2", "3", "--contact-sheet", mode="tall_fits")
        self.assertEqual(got_fit["contact_sheet"], "contact_sheet.png")
        self.assertNotIn("contact_sheet_truncated", got_fit)
        self.assertEqual(err_fit, "")
        self.assertTrue(any("gridTemplateColumns" in line for line in self.log.read_text().splitlines()))

        # Extreme sheet that still exceeds SHEET_MAX_HEIGHT even at max columns: warns and flags
        got_trunc, err_trunc = self.run_render("--at", "0", "1", "2", "3", "--contact-sheet", mode="tall_trunc")
        self.assertEqual(got_trunc["contact_sheet"], "contact_sheet.png")
        self.assertTrue(got_trunc["contact_sheet_truncated"])
        self.assertIn("contact_sheet.png truncated at 16000 px", err_trunc)
        clip = json.loads((self.out / "contact_sheet.png").read_bytes())
        self.assertEqual(clip["height"], render.SHEET_MAX_HEIGHT)


class ReaderPlaceholderWarnings(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve()
        (self.ws / "pjl").mkdir()
        for name in ("reader.py", "render.py", "choose_agents.py", "framework.json", "config.json"):
            shutil.copy2(FW / name, self.ws / "pjl" / name)
        shutil.copytree(ROOT / "agents", self.ws / "agents", ignore=shutil.ignore_patterns("__pycache__"))
        self.case = self.ws / "pjl/cases/lift-R01"
        self.case.mkdir(parents=True)
        (self.ws / "pjl/agent_choice.json").write_text(
            json.dumps({"framework": "pjl", "slots": {"investigator": {"cli": "claude-code", "model": "opus"}}, "custom": {}})
        )
        self.reader = load("pjl_reader_191", self.ws / "pjl/reader.py")
        self.ch = self.reader.choose_agents()
        self.lib = self.ch.shared()

    def run_reader(self, *args, render_stdout=""):
        def fake_run(cmd, **_):
            out = Path(cmd[cmd.index("--out") + 1])
            out.mkdir(parents=True, exist_ok=True)
            (out / "page_01.png").write_bytes(b"png")
            return subprocess.CompletedProcess(cmd, 0, render_stdout, "")

        def fake_agent(a, model, prompt, ws, logs, phase, record, timeout):
            Path(record["report"]).write_text("Done.")
            return 0

        lib = mock.Mock(wraps=self.lib, run=fake_agent)
        ch = mock.Mock(wraps=self.ch, shared=lambda: lib, NotConfigured=self.ch.NotConfigured)
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch("sys.argv", ["reader.py", *map(str, args)]),
            mock.patch.object(self.reader, "choose_agents", lambda: ch),
            mock.patch.object(self.reader.subprocess, "run", fake_run),
            mock.patch.object(self.reader.Path, "cwd", lambda: self.ws),
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            code = self.reader.main()
        return code, out.getvalue(), err.getvalue()

    def test_warns_once_when_page_has_placeholders(self):
        (self.case / "explanation.html").write_text(
            "<html><head><title>CASE-ID explanation</title></head><body><p>TODO</p></body></html>"
        )
        payload = json.dumps({"unfilled_placeholders": ["CASE-ID", "TODO"]})
        code, _, err = self.run_reader(self.case, render_stdout=payload)
        self.assertEqual(code, 0)
        self.assertEqual(err.count("reader.py: warning: unfilled template placeholder(s)"), 1)
        self.assertIn("CASE-ID, TODO", err)

    def test_warns_from_render_json_when_render_py_not_beside_reader(self):
        (self.ws / "pjl/render.py").unlink()
        (self.case / "explanation.html").write_text("<p>ok</p>")
        payload = json.dumps({"unfilled_placeholders": ["{{missing}}"]})
        code, _, err = self.run_reader(self.case, render_stdout=payload)
        self.assertEqual(code, 0)
        self.assertEqual(err.count("{{missing}}"), 1)
        self.assertEqual(self.reader._render_placeholders("not-json"), [])

    def test_page_placeholders_handles_unloaded_spec(self):
        (self.case / "explanation.html").write_text("<p>TODO</p>")
        with mock.patch("importlib.util.spec_from_file_location", return_value=None):
            self.assertEqual(self.reader.page_placeholders(self.case / "explanation.html"), [])


class ExportFindingPageUrls(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name).resolve()
        self.ws, self.repo = self.d / "ws", self.d / "repo"
        self.pjl = self.ws / "pjl"
        (self.pjl / "logs").mkdir(parents=True)
        (self.repo / "contributions").mkdir(parents=True)
        p = mock.patch.object(export, "REMOVED", [])
        p.start()
        self.addCleanup(p.stop)

    def run_export(self, *args):
        out, err = io.StringIO(), io.StringIO()
        argv = [
            "--workspace",
            str(self.ws),
            "--repo",
            str(self.repo),
            "--benchmark",
            "robocasa",
            "--case",
            "Slide Dishwasher Rack",
            "--run-id",
            "2026-12-31-shaal-r1",
            "--orchestrator",
            "human",
            *args,
        ]
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = export.main(argv)
        return code, out.getvalue(), err.getvalue()

    def test_prints_expected_live_finding_url_matching_site_build(self):
        cdir = self.pjl / "cases" / "slide_rack-R01"
        (cdir / "evidence").mkdir(parents=True)
        (cdir / "case.md").write_text("## claim\nJoint passes limit.\n")
        (cdir / "ruling.md").write_text("## answers\n| Q8 | yes | flips |\n## overall\nbug\n")
        (cdir / "explanation.html").write_text("<html><body><p>Explained.</p></body></html>")
        (cdir / "evidence" / "key.mp4").write_bytes(b"mp4")

        code, out, err = self.run_export()
        self.assertEqual(code, 0, err)
        want_slug = site_build.R.slug("Slide Dishwasher Rack")
        want_url = f"https://solvesim2real.com/sim/robocasa/{want_slug}/2026-12-31-shaal-r1/slide_rack-R01.html"
        self.assertIn("Expected live finding page(s) once the SolveSim2Real PR merges:", out)
        self.assertIn(f"slide_rack-R01: {want_url}", out)
        self.assertIn("upstream PR description", out)

    def test_no_url_printed_when_record_only_or_no_media(self):
        cdir = self.pjl / "cases" / "slide_rack-R01"
        cdir.mkdir(parents=True)
        (cdir / "case.md").write_text("## claim\nJoint passes limit.\n")
        code, out, err = self.run_export("--record-only")
        self.assertEqual(code, 0, err)
        self.assertNotIn("Expected live finding page(s)", out)


if __name__ == "__main__":
    unittest.main()
