"""Regression checks for export.py select_cited(): which files are cited, which copies are dropped, in any order."""

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


export = load("pjl_export_select_under_test", FW / "export.py")


class SelectCited(unittest.TestCase):
    def make_sources(self, root: Path):
        files = {
            "cases/c-R01/case.md": (
                "# Case\n"
                "Data: evidence/data.json and unique.txt.\n"
                "Shared name: same.txt should not match.\n"
                "Traces: evidence/traces/.\n"
                "Probes: `evidence/probes/s*_*.json`.\n"
                "Copies: evidence/copies/.\n"
                "Duplicate folder: evidence/dups/.\n"
                "Line end folder: evidence/line/\n"
                "Cross folder: pjl/fixes/c-F01/evidence/fix_extra.txt.\n"
                "Omitted: evidence/omit/secret.txt.\n"
            ),
            "cases/c-R01/unique.txt": "unique",
            "cases/c-R01/dup1/same.txt": "dup one",
            "cases/c-R01/dup2/same.txt": "dup two",
            "cases/c-R01/evidence/data.json": '{"v": 1}',
            "cases/c-R01/evidence/traces/t1.json": "trace1",
            "cases/c-R01/evidence/traces/deep/t2.json": "trace2",
            "cases/c-R01/evidence/copies/copy.json": '{"v": 1}',
            "cases/c-R01/evidence/dups/a.json": "identical",
            "cases/c-R01/evidence/dups/z.json": "identical",
            "cases/c-R01/evidence/line/line.txt": "line end folder",
            "cases/c-R01/evidence/probes/s1_a.json": "probe",
            "cases/c-R01/evidence/probes/other.json": "probe other",
            "cases/c-R01/evidence/notcited.txt": "never cited",
            "cases/c-R01/evidence/omit/secret.txt": "secret",
            "fixes/c-F01/fix.md": ("Transitive: evidence/transitive.txt\nGlob: evidence/g*/g*.txt\n"),
            "fixes/c-F01/evidence/transitive.txt": "transitive",
            "fixes/c-F01/evidence/fix_extra.txt": "extra",
            "fixes/c-F01/evidence/g1/g1a.txt": "glob one",
            "fixes/c-F01/evidence/g1/other.txt": "glob other",
        }
        sources = {}
        for rel, text in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
            sources[rel] = p
        return sources

    def test_selection_on_representative_set(self):
        with tempfile.TemporaryDirectory() as t:
            sources = self.make_sources(Path(t))
            got = export.select_cited(sources, lambda rel: "/omit/" in rel)
        self.assertEqual(
            got,
            sorted(
                [
                    "cases/c-R01/case.md",
                    "cases/c-R01/unique.txt",
                    "cases/c-R01/evidence/data.json",
                    "cases/c-R01/evidence/traces/t1.json",
                    "cases/c-R01/evidence/traces/deep/t2.json",
                    "cases/c-R01/evidence/dups/a.json",
                    "cases/c-R01/evidence/line/line.txt",
                    "cases/c-R01/evidence/probes/s1_a.json",
                    "fixes/c-F01/fix.md",
                    "fixes/c-F01/evidence/transitive.txt",
                    "fixes/c-F01/evidence/g1/g1a.txt",
                    "fixes/c-F01/evidence/fix_extra.txt",
                ]
            ),
        )
        self.assertNotIn("cases/c-R01/evidence/copies/copy.json", got)
        self.assertNotIn("cases/c-R01/evidence/dups/z.json", got)
        self.assertNotIn("cases/c-R01/evidence/omit/secret.txt", got)
        self.assertNotIn("cases/c-R01/dup1/same.txt", got)
        self.assertNotIn("cases/c-R01/dup2/same.txt", got)
        self.assertNotIn("cases/c-R01/evidence/probes/other.json", got)
        self.assertNotIn("cases/c-R01/evidence/notcited.txt", got)

    def test_omitted_citing_file_is_not_followed(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            files = {
                "cases/c-R01/case.md": "See private/notes.md.\n",
                "cases/c-R01/private/notes.md": "See evidence/hidden.txt.\n",
                "cases/c-R01/evidence/hidden.txt": "hidden",
            }
            sources = {}
            for rel, text in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(text, encoding="utf-8")
                sources[rel] = p
            got = export.select_cited(sources, lambda rel: rel.startswith("cases/c-R01/private/"))
        self.assertEqual(got, ["cases/c-R01/case.md"])

    # note1.md reaches x.json through its folder, note2.md by name; fix.md names an identical file
    NAMED_LATER = {
        "cases/c-R01/case.md": "See evidence/note1.md and evidence/note2.md.\n",
        "cases/c-R01/evidence/note1.md": "Traces: evidence/t/.\n",
        "cases/c-R01/evidence/note2.md": "The trace evidence/t/x.json shows it.\n",
        "cases/c-R01/evidence/t/x.json": "same",
        "cases/c-R01/evidence/t/self.py": "# self.py: a copy that only names itself\n",
        "fixes/c-F01/fix.md": "See evidence/x.json and evidence/tool.py.\n",
        "fixes/c-F01/evidence/x.json": "same",
        "fixes/c-F01/evidence/tool.py": "# self.py: a copy that only names itself\n",
    }

    def write(self, root, files):
        for rel, text in files.items():
            p = root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        return {rel: root / rel for rel in files}

    def test_file_named_after_its_folder_is_kept(self):
        expected = sorted(set(self.NAMED_LATER) - {"cases/c-R01/evidence/t/self.py"})
        for swap in (False, True):  # whichever note is read first
            files = dict(self.NAMED_LATER)
            if swap:
                a, b = "cases/c-R01/evidence/note1.md", "cases/c-R01/evidence/note2.md"
                files[a], files[b] = files[b], files[a]
            with self.subTest(swap=swap), tempfile.TemporaryDirectory() as t:
                self.assertEqual(export.select_cited(self.write(Path(t), files), lambda rel: False), expected)

    def test_selection_does_not_depend_on_the_hash_seed(self):
        code = (
            "import importlib.util, json, sys\nfrom pathlib import Path\n"
            "spec = importlib.util.spec_from_file_location('e', sys.argv[1])\n"
            "m = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(m)\n"
            "root = Path(sys.argv[2])\n"
            "print(json.dumps(m.select_cited({r: root / r for r in json.loads(sys.argv[3])}, lambda rel: False)))\n"
        )
        with tempfile.TemporaryDirectory() as t:
            self.write(Path(t), self.NAMED_LATER)
            got = {
                subprocess.run(
                    [sys.executable, "-c", code, str(FW / "export.py"), t, json.dumps(list(self.NAMED_LATER))],
                    env={**os.environ, "PYTHONHASHSEED": str(seed)},
                    check=True,
                    text=True,
                    capture_output=True,
                ).stdout
                for seed in range(8)
            }
        self.assertEqual(len(got), 1)
        self.assertIn("cases/c-R01/evidence/t/x.json", json.loads(got.pop()))


if __name__ == "__main__":
    unittest.main()
