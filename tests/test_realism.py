"""tools/realism: the comparison and the reference file (no simulator needed)."""
import importlib.util
import json
import unittest
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "tools" / "realism"
spec = importlib.util.spec_from_file_location("realism", DIR / "realism.py")
realism = importlib.util.module_from_spec(spec)
spec.loader.exec_module(realism)


class RealismTest(unittest.TestCase):
    def test_compare(self):
        self.assertEqual(realism.compare(16, 16, [150, 200]), ("light", 9.4))
        self.assertEqual(realism.compare(3000, 3000, [500, 1500]), ("heavy", 2.0))
        self.assertEqual(realism.compare(64, 64, [22, 58]), ("close", None))
        self.assertEqual(realism.compare(64, 64, None), ("unchecked", None))

    def test_references_are_sourced(self):
        refs = json.loads((DIR / "refs.json").read_text(encoding="utf-8"))
        for body, ref in refs["objects"].items():
            with self.subTest(body=body):
                self.assertTrue(ref["name"] and ref["basis"])
                if ref["real"]:
                    self.assertTrue(0 < ref["real"][0] <= ref["real"][1])
                    self.assertTrue(ref.get("src"))
                for key in ref.get("src", []):
                    self.assertIn(key, refs["sources"])

    def test_report_orders_flags_first(self):
        refs = {"ignore": ["table"], "objects": {"can": {"name": "Can", "real": [150, 200], "basis": "x"}}}
        row = lambda body, g: {"env": "E", "body": body, "mass_g": [g], "size_cm": [1, 1, 1], "friction": 1.0}
        rows = realism.report([{"rows": [row("new", 5), row("table", 9), row("can", 16)], "pad_friction": 2.0}], refs)
        self.assertEqual([(r["body"], r["flag"]) for r in rows], [("can", "light"), ("new", "unchecked")])


if __name__ == "__main__":
    unittest.main()
