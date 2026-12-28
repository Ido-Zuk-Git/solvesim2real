"""tools/vouch.py: what a maintainer is shown, and when nothing is recorded."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import vouch


class Vouch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        bench = {"id": "b", "cases": [{"id": "c"}, {"id": "d"}], "activity": {"status": "active"}}
        run = {"id": "r1", "status": "active", "findings": [{"id": "f", "title": "t\u202e", "claim": "c"}]}
        self.write("registry/benchmarks/b.json", bench)
        self.write("registry/progress/b/c.json", {"benchmark": "b", "case": "c", "runs": [run]})

    def write(self, name, doc):
        p = self.root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(doc if isinstance(doc, str) else json.dumps(doc))

    def main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                code = vouch.main([*args, "--root", str(self.root)])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def test_vouch(self):
        self.assertEqual(self.main(), (0, "not read: b/c/r1\n"))
        code, out = self.main("--read", "b/c/r1")
        self.assertEqual(code, 0)
        self.assertIn(r"t\u202e", out)  # a letter that could hide text is shown as its code
        self.assertEqual(self.main(), (0, ""))
        for args, needle in ((["b/c/r2"], "no such run: b/c/r2"), (["--read"], "--read needs the runs you have read")):
            code, out = self.main(*args)
            self.assertEqual(code, 2)
            self.assertIn(needle, out)

    def test_vouch_records_nothing_when_a_file_cannot_be_read(self):
        self.write("registry/progress/b/d.json", "{")
        code, out = self.main("--read", "b/c/r1")
        self.assertEqual(code, 1)
        self.assertIn("registry/progress/b/d.json: not valid JSON", out)
        self.assertFalse((self.root / "registry/vouched.json").exists())


if __name__ == "__main__":
    unittest.main()
