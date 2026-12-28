"""tools/open_cases.py: what it lists, and its answer to a benchmark or a case that does not exist."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import open_cases


class OpenCases(unittest.TestCase):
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
                code = open_cases.main([*args, "--root", str(self.root)])
            except SystemExit as e:
                code = e.code
        return code, out.getvalue()

    def test_open_cases(self):
        self.assertEqual(self.main("b"), (0, "taken: c\nopen: d\n"))
        for args, needle in (
            (["--case", "c"], "--suite and --case need a benchmark"),
            (["x"], "no benchmark 'x'; known: b"),
            (["b", "--case", "x"], "no such case"),
        ):
            code, out = self.main(*args)
            self.assertEqual(code, 2)
            self.assertIn(needle, out)


if __name__ == "__main__":
    unittest.main()
