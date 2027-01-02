"""Regression tests for reproduce.py cache-line normalization, static evidence inputs, and --force reruns."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

FW = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop"


class ReproduceErgonomics(unittest.TestCase):
    """End-to-end checks for reproduce.py improvements from issues #180, #182, #188, and #191."""

    BASE_BLOCK = """CASE=pjl/cases/s-R01
$RUN --out $CASE/runs/as_is
$PY $CASE/evidence/reduce.py $CASE/runs/as_is/run.json $CASE/evidence/numbers.json
"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve() / "ws"
        self.case = self.ws / "pjl/cases/s-R01"
        (self.case / "evidence").mkdir(parents=True)
        (self.case / "runs").mkdir()
        shutil.copy(FW / "reproduce.py", self.ws / "pjl/reproduce.py")
        (self.ws / "sim.sh").write_text('mkdir -p "$2"; echo \'{"x": 1.0}\' > "$2/run.json"\n', encoding="utf-8")
        (self.ws / "SCENE.md").write_text(
            f'## commands\n```bash\nRUN="bash sim.sh"\nPY={sys.executable}\n```\n', encoding="utf-8"
        )
        (self.case / "evidence/reduce.py").write_text(
            "import json, sys\njson.dump({'x': json.load(open(sys.argv[1]))['x']}, open(sys.argv[2], 'w'))\n",
            encoding="utf-8",
        )
        (self.case / "evidence/numbers.json").write_text('{"x": 1.0}', encoding="utf-8")
        self.write_case(
            ["- numbers.json | measurement | both | Q1 | measured x"],
            self.BASE_BLOCK,
        )

    def write_case(self, evidence_lines, commands):
        ev = "\n".join(evidence_lines)
        (self.case / "case.md").write_text(
            f"## evidence\n{ev}\n\n## reproduce\n```bash\n{commands}```\n",
            encoding="utf-8",
        )

    def run_reproduce(self, *args, out=None):
        out_dir = out or (self.case / "runs/reproduce")
        r = subprocess.run(
            [sys.executable, "pjl/reproduce.py", "pjl/cases/s-R01", *args],
            cwd=self.ws,
            text=True,
            capture_output=True,
        )
        jf = out_dir / "reproduce.json"
        return r, json.loads(jf.read_text(encoding="utf-8")) if jf.is_file() else None

    def test_ignores_flip_and_push_cache_count_footer_only(self):
        orig_flips = (
            "5 of 10 results change (5 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips\n"
            "\n"
            "| scene | seed | as_is | fix | harmless1 |\n"
            "|---|---|---|---|---|\n"
            "| scene | 0 | success | failure (flip) | success |\n"
            "\n"
            "0 of 40 runs were taken from earlier tests\n"
        )
        cached_flips = orig_flips.replace(
            "0 of 40 runs were taken from earlier tests",
            "40 of 40 runs were taken from earlier tests: not an independent repeat (--fresh makes them again)",
        )
        orig_pushes = (
            "as is: 8 of 10 succeed\n"
            "\n"
            "| push | pairs | success to failure | failure to success | changed seeds | |\n"
            "|---|---|---|---|---|---|\n"
            "| a | 10 | 4 | 0 | 0, 1, 2, 3 |  |\n"
            "\n"
            "10 of 20 runs were taken from earlier tests: not an independent repeat (--fresh makes them again)\n"
        )
        cached_pushes = orig_pushes.replace("10 of 20 runs", "20 of 20 runs")
        (self.case / "evidence/flips.md").write_text(orig_flips, encoding="utf-8")
        (self.case / "evidence/variants.md").write_text(orig_pushes, encoding="utf-8")
        (self.ws / "new_flips.md").write_text(cached_flips, encoding="utf-8")
        (self.ws / "new_pushes.md").write_text(cached_pushes, encoding="utf-8")
        self.write_case(
            [
                "- numbers.json | measurement | both | Q1 | measured x",
                "- flips.md | measurement | both | Q8 | flip test",
                "- variants.md | measurement | both | Q7 | push table",
            ],
            self.BASE_BLOCK + "cp new_flips.md $CASE/evidence/flips.md\ncp new_pushes.md $CASE/evidence/variants.md\n",
        )
        r, got = self.run_reproduce("--tol", "0")
        self.assertEqual(
            (r.returncode, got["same"], got["differs"], got["not_made"]),
            (0, ["evidence/flips.md", "evidence/numbers.json", "evidence/variants.md"], [], []),
            r.stdout + r.stderr,
        )

    def test_flip_table_real_differences_still_fail(self):
        orig = (
            "5 of 10 results change (5 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips\n"
            "\n"
            "0 of 40 runs were taken from earlier tests\n"
        )
        (self.case / "evidence/flips.md").write_text(orig, encoding="utf-8")
        for label, bad in (
            (
                "different total runs",
                orig.replace(
                    "0 of 40 runs were taken from earlier tests",
                    "80 of 80 runs were taken from earlier tests: not an independent repeat (--fresh makes them again)",
                ),
            ),
            (
                "different verdict count",
                orig.replace("5 of 10", "4 of 10").replace(
                    "0 of 40 runs were taken from earlier tests",
                    "40 of 40 runs were taken from earlier tests: not an independent repeat (--fresh makes them again)",
                ),
            ),
            ("missing footer line", orig.splitlines()[0] + "\n"),
        ):
            with self.subTest(label=label):
                (self.ws / "bad_flips.md").write_text(bad, encoding="utf-8")
                self.write_case(
                    [
                        "- numbers.json | measurement | both | Q1 | measured x",
                        "- flips.md | measurement | both | Q8 | flip test",
                    ],
                    self.BASE_BLOCK + "cp bad_flips.md $CASE/evidence/flips.md\n",
                )
                r, got = self.run_reproduce("--force")
                self.assertEqual((r.returncode, got["differs"]), (1, ["evidence/flips.md"]), r.stdout + r.stderr)

    def test_static_inputs_other_kind_and_cited_judge_copies_not_flagged_as_not_made(self):
        (self.case / "evidence/helper.sh").write_text("#!/bin/sh\ntrue\n", encoding="utf-8")
        (self.case / "evidence/diffs").mkdir()
        (self.case / "evidence/diffs/harmless_up.diff").write_text("--- a\n+++ b\n", encoding="utf-8")
        (self.case / "evidence/alt.patch").write_text("--- a\n+++ b\n", encoding="utf-8")
        (self.case / "evidence/flip_plan.md").write_text("plan written before runs\n", encoding="utf-8")
        (self.case / "evidence/judge_flips.md").write_text("judge flip table\n", encoding="utf-8")
        (self.case / "evidence/parts_judge.txt").write_text("judge parts\n", encoding="utf-8")
        (self.case / "evidence/flips_seeds_34_49.md").write_text("extra judge seeds\n", encoding="utf-8")
        (self.case / "evidence/probe_copy.md").write_text("made by judge\n", encoding="utf-8")
        self.write_case(
            [
                "- numbers.json | measurement | both | Q1 | measured x",
                "- reduce.py | code | none | Q1 | analysis script",
                "- helper.sh | code | none | Q1 | shell helper",
                "- diffs/harmless_up.diff | code | none | Q8 | +5% control",
                "- alt.patch | code | none | Q7 | alternative patch",
                "- flip_plan.md | other | none | Q8 | the plan, written before the runs",
                "- judge_flips.md | measurement | both | Q8 | flip test on last third",
                "- parts_judge.txt | measurement | both | Q3 | parts check",
                "- flips_seeds_34_49.md | measurement | both | Q8 | the Judge's run on seeds 34-49",
                "- probe_copy.md | measurement | both | Q7 | made by the Judge on 10 seeds",
            ],
            self.BASE_BLOCK,
        )
        r, got = self.run_reproduce()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(got["not_made"], [])
        self.assertEqual(
            got["static"],
            [
                "alt.patch",
                "diffs/harmless_up.diff",
                "flip_plan.md",
                "flips_seeds_34_49.md",
                "helper.sh",
                "judge_flips.md",
                "parts_judge.txt",
                "probe_copy.md",
                "reduce.py",
            ],
        )
        for name in ("reduce.py", "flip_plan.md", "judge_flips.md"):
            self.assertIn(f"- {name}: not made by the block: taken as a hand-written input or a Judge file", r.stdout)

    def test_unwritten_generated_output_mid_sentence_judge_and_log_still_fail(self):
        (self.case / "evidence/missing_out.md").write_text("old\n", encoding="utf-8")
        (self.case / "evidence/sweep.json").write_text("{}\n", encoding="utf-8")
        (self.case / "evidence/inertials.json").write_text("{}\n", encoding="utf-8")
        (self.case / "evidence/trace.csv").write_text("t,x\n0,1\n", encoding="utf-8")
        (self.case / "evidence/drop.json").write_text("{}\n", encoding="utf-8")
        (self.case / "evidence/gen.diff").write_text("old diff\n", encoding="utf-8")
        self.write_case(
            [
                "- numbers.json | measurement | both | Q1 | measured x",
                "- missing_out.md | measurement | both | Q8 | flip test for the Judge to inspect",
                "- sweep.json | measurement | both | Q7 | sweep requested by the Judge",
                "- inertials.json | measurement | none | Q4 | PR #878 inertials (the Judge's test re-run, identical)",
                "- trace.csv | log | both | Q1 | logged time series",
                "- drop.json | other | both | Q3 | the data of the page's figures",
                "- gen.diff | code | none | Q3 | generated diff",
            ],
            self.BASE_BLOCK + 'echo "new diff" > $CASE/evidence/gen.diff\n',
        )
        r, got = self.run_reproduce()
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertEqual(got["not_made"], ["drop.json", "inertials.json", "missing_out.md", "sweep.json", "trace.csv"])
        self.assertEqual(got["differs"], ["evidence/gen.diff"])
        self.assertEqual(got["static"], [])

    def test_shadowing_script_still_fails_even_when_listed_as_static(self):
        (self.case / "evidence/statistics.py").write_text("x = 1\n", encoding="utf-8")
        self.write_case(
            [
                "- numbers.json | measurement | both | Q1 | measured x",
                "- statistics.py | code | none | Q1 | helper script",
            ],
            self.BASE_BLOCK,
        )
        r, got = self.run_reproduce()
        self.assertEqual(
            (r.returncode, got["not_made"], got["static"], got["shadows"]), (1, [], ["statistics.py"], ["evidence/statistics.py"])
        )

    def test_force_replaces_existing_copy_and_preserves_siblings(self):
        out = self.case / "runs/reproduce"
        r1, got1 = self.run_reproduce()
        self.assertEqual((r1.returncode, got1["same"]), (0, ["evidence/numbers.json"]), r1.stdout + r1.stderr)
        sentinel = out / "keep_me.txt"
        sentinel.write_text("do not delete", encoding="utf-8")
        stale = out / "case/stale.txt"
        stale.write_text("leftover", encoding="utf-8")

        # Without --force, refuses and mentions both --force and --out
        r2, _ = self.run_reproduce()
        self.assertEqual(r2.returncode, 2)
        self.assertIn("--force", r2.stderr)
        self.assertIn("give another --out", r2.stderr)
        self.assertTrue(stale.is_file())

        # With --force --dry-run, prints script and does NOT remove existing copy
        r_dry, _ = self.run_reproduce("--force", "--dry-run")
        self.assertEqual(r_dry.returncode, 0, r_dry.stderr)
        self.assertIn("CASE=pjl/cases/s-R01/runs/reproduce/case\n", r_dry.stdout)
        self.assertTrue(stale.is_file())

        # With --force (and -f), removes only out/case and succeeds
        for flag in ("--force", "-f"):
            with self.subTest(flag=flag):
                stale.write_text("leftover", encoding="utf-8")
                r3, got3 = self.run_reproduce(flag)
                self.assertEqual((r3.returncode, got3["same"]), (0, ["evidence/numbers.json"]), r3.stdout + r3.stderr)
                self.assertFalse(stale.exists())
                self.assertEqual(sentinel.read_text(encoding="utf-8"), "do not delete")

    def test_force_on_fresh_out_and_file_or_symlink_copy(self):
        # Fresh --out where copy does not yet exist
        out = self.ws / "custom_out"
        r, got = self.run_reproduce("--out", "custom_out", "--force", out=out)
        self.assertEqual((r.returncode, got["same"]), (0, ["evidence/numbers.json"]), r.stdout + r.stderr)

        # Existing copy is a symlink to another folder: unlinks symlink only, target stays intact
        target = self.ws / "precious"
        target.mkdir()
        (target / "important.txt").write_text("safe", encoding="utf-8")
        shutil.rmtree(out / "case")
        (out / "case").symlink_to(target)
        r2, got2 = self.run_reproduce("--out", "custom_out", "--force", out=out)
        self.assertEqual((r2.returncode, got2["same"]), (0, ["evidence/numbers.json"]), r2.stdout + r2.stderr)
        self.assertEqual((target / "important.txt").read_text(encoding="utf-8"), "safe")

        # Broken symlink without --force is still refused
        shutil.rmtree(out / "case")
        (out / "case").symlink_to(self.ws / "does_not_exist")
        r_broken, _ = self.run_reproduce("--out", "custom_out", out=out)
        self.assertEqual(r_broken.returncode, 2)
        self.assertIn("--force", r_broken.stderr)

        # Regular file at out/case is safely unlinked with --force
        (out / "case").unlink()
        (out / "case").write_text("not a dir", encoding="utf-8")
        r3, got3 = self.run_reproduce("--out", "custom_out", "--force", out=out)
        self.assertEqual((r3.returncode, got3["same"]), (0, ["evidence/numbers.json"]), r3.stdout + r3.stderr)

    def test_force_never_deletes_when_validation_fails(self):
        # Path outside workspace with an existing case/ folder
        outside = self.ws.parent / "outside_dir"
        (outside / "case").mkdir(parents=True)
        (outside / "case/keep.txt").write_text("safe", encoding="utf-8")
        r1, _ = self.run_reproduce("--out", "../outside_dir", "--force", out=outside)
        self.assertEqual(r1.returncode, 2)
        self.assertTrue((outside / "case/keep.txt").is_file())

        # Path inside case outside runs/ with an existing case/ folder
        bad_inside = self.case / "evidence/sub"
        (bad_inside / "case").mkdir(parents=True)
        (bad_inside / "case/keep.txt").write_text("safe", encoding="utf-8")
        r2, _ = self.run_reproduce("--out", "pjl/cases/s-R01/evidence/sub", "--force", out=bad_inside)
        self.assertEqual(r2.returncode, 2)
        self.assertTrue((bad_inside / "case/keep.txt").is_file())

        # Invalid case.md (no reproduce block) with existing copy
        out = self.case / "runs/reproduce"
        (out / "case").mkdir(parents=True)
        (out / "case/keep.txt").write_text("safe", encoding="utf-8")
        (self.case / "case.md").write_text("## claim\nx\n", encoding="utf-8")
        r3, _ = self.run_reproduce("--force", out=out)
        self.assertEqual(r3.returncode, 2)
        self.assertTrue((out / "case/keep.txt").is_file())

    def test_force_refuses_unrelated_out_without_reproduce_sh(self):
        other = self.ws / "other"
        (other / "case").mkdir(parents=True)
        (other / "case/mine.txt").write_text("precious user data", encoding="utf-8")
        r, _ = self.run_reproduce("--out", "other", "--force", out=other)
        self.assertEqual(r.returncode, 2)
        self.assertIn("reproduce.sh", r.stderr)
        self.assertEqual((other / "case/mine.txt").read_text(encoding="utf-8"), "precious user data")

    def test_force_clears_stale_reproduce_json_before_running(self):
        out = self.case / "runs/reproduce"
        r1, got1 = self.run_reproduce()
        self.assertEqual((r1.returncode, got1["exit"]), (0, 0), r1.stdout + r1.stderr)
        self.assertTrue((out / "reproduce.json").is_file())

        # During the forced rerun, stale reproduce.json must already be gone before the block executes
        marker = self.ws / "json_missing_during_run"
        self.write_case(
            ["- numbers.json | measurement | both | Q1 | measured x"],
            f'CASE=pjl/cases/s-R01\ntest ! -e "$CASE/../reproduce.json"\necho ok > "{marker}"\nexit 7\n',
        )
        r2, got2 = self.run_reproduce("--force")
        self.assertTrue(marker.is_file(), "stale reproduce.json was still present when the forced rerun started")
        self.assertEqual((r2.returncode, got2["exit"]), (1, 7), r2.stdout + r2.stderr)


if __name__ == "__main__":
    unittest.main()
