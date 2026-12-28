"""The checks of CI on code (.github/workflows/validate.yml) leave nothing out, and tools/check.sh runs the same ones."""

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = (ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8")
SCRIPT = (ROOT / "tools/check.sh").read_text(encoding="utf-8")


def tracked(*patterns: str) -> list[str]:
    out = subprocess.run(["git", "ls-files", *patterns], cwd=ROOT, text=True, capture_output=True, check=True).stdout
    return [f for f in out.splitlines() if not f.startswith("contributions/")]


class Gate(unittest.TestCase):
    def test_every_file_is_in_a_checked_folder(self):
        """Types and coverage are measured per folder: Python elsewhere would be checked by neither."""
        folders = re.search(r"^files = (.+)$", (ROOT / "mypy.ini").read_text(encoding="utf-8"), re.M)[1].split(", ")
        self.assertIn(f"--source={','.join(folders)} ", WORKFLOW)
        for f in tracked("*.py"):
            self.assertIn(f.split("/")[0], [*folders, "tests"], f)
        for f in tracked("*.js", "*.css"):
            self.assertTrue(f.startswith("site/static/"), f)  # biome.jsonc
        self.assertEqual(tracked("*.ts", "*.jsx", "*.tsx", "*.mjs", "*.ipynb"), [])

    def test_the_local_command_runs_the_same_checks(self):
        for command in (
            "ruff format --diff .",
            "ruff check",
            "mypy --platform linux",
            "mypy --platform darwin",
            "shfmt -i 2 -ci -bn -d",
            "shellcheck",
            "yamllint --strict",
            "actionlint",
            "zizmor --offline --no-progress .github",
            "codespell",
            "tools/validate.py",
            "coverage run -m unittest discover -s tests",
            "coverage run --source=",
            "coverage report",
            "diff-cover coverage.xml",
            "tools/check_tests.py --base",
        ):
            with self.subTest(command):
                self.assertIn(command, WORKFLOW)
                self.assertIn(command, SCRIPT)

    def test_one_version_of_biome(self):
        texts = [WORKFLOW, SCRIPT, (ROOT / "biome.jsonc").read_text(encoding="utf-8")]
        versions = {v for t in texts for v in re.findall(r"(?:biome@|schemas/)(\d+\.\d+\.\d+)", t)}
        self.assertEqual(len(versions), 1, versions)


if __name__ == "__main__":
    unittest.main()
