"""The loop's shared helpers (lib/): memory and slot limits, capped and plain commands, git exports, path spellings, what a
kept run depends on, credentials."""

import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

LIB = Path(__file__).resolve().parent.parent / "frameworks" / "physicist-judge-loop" / "lib"


def load(name):
    spec = importlib.util.spec_from_file_location(f"pjl_lib_{name}", LIB / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


common, paths, inputs, leaks, checkout = map(load, ("common", "paths", "inputs", "leaks", "checkout"))


class Folder(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="pjl-lib-test-")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name).resolve()

    def env(self, **kw):
        """These environment variables for the rest of the test; None removes one."""
        kept = {k: v for k, v in os.environ.items() if k not in kw}
        patch = mock.patch.dict(os.environ, kept | {k: v for k, v in kw.items() if v is not None}, clear=True)
        patch.start()
        self.addCleanup(patch.stop)

    def program(self, name, text):
        f = self.tmp / name
        f.write_text(text)
        f.chmod(0o755)
        return f


class Limits(Folder):
    def test_defaults_and_settings(self):
        self.env(PJL_MIN_FREE_MB=None, PJL_CAP_SIM=None, PJL_CAP_RENDER="")
        self.assertEqual((common.min_free_mb(), common.cap_sim(), common.cap_render()), (4096, "4G", "2G"))
        self.env(PJL_MIN_FREE_MB="100", PJL_CAP_SIM="8G", PJL_CAP_RENDER="1G")
        self.assertEqual((common.min_free_mb(), common.cap_sim(), common.cap_render()), (100, "8G", "1G"))

    def test_memory_of_linux(self):
        for text, mb in (("MemTotal: 9 kB\nMemAvailable:   2097152 kB\n", 2048), ("MemTotal: 9 kB\n", 0)):
            with mock.patch("builtins.open", return_value=io.StringIO(text)):
                self.assertEqual(common.memfree_mb(), mb)

    def test_too_little_memory_is_refused_with_exit_code_6(self):
        self.env(PJL_MIN_FREE_MB="500")
        with mock.patch.object(common, "memfree_mb", return_value=400):
            with self.assertRaises(common.LoopError) as e:
                common.require_memory()
            self.assertEqual(e.exception.code, 6)
            self.assertIn("only 400 MB available (< 500 MB", str(e.exception))
            common.require_memory(300)  # the caller's own limit counts instead

    def test_a_second_job_waits_for_the_slot(self):
        self.env(PJL_SLOT_DIR=str(self.tmp / "slots"), PJL_SLOTS=None)
        first, err = common.acquire_slot("one"), io.StringIO()
        with redirect_stderr(err), mock.patch.object(common.time, "sleep", side_effect=lambda _s: first.close()) as sleep:
            second = common.acquire_slot("two")
        self.addCleanup(second.close)
        sleep.assert_called_once_with(2)
        self.assertEqual(Path(second.name).name, "slot_0.lock")
        self.assertIn("two: all 1 slots busy, waiting", err.getvalue())
        self.assertIn("two: got slot 0 after waiting", err.getvalue())

    def test_two_slots_hold_two_jobs(self):
        self.env(PJL_SLOT_DIR=str(self.tmp), PJL_SLOTS="2")
        with common.acquire_slot("one") as a, common.acquire_slot("two") as b:
            self.assertEqual([Path(f.name).name for f in (a, b)], ["slot_0.lock", "slot_1.lock"])


class Commands(Folder):
    def test_capped_command(self):
        fake = self.program("capped", '#!/bin/sh\necho "$CAP|$XDG_RUNTIME_DIR|$KEY|$*"\necho no >&2\nexit 3\n')
        self.env(XDG_RUNTIME_DIR="/run/me", PJL_CAP_SIM="5G", PJL_MIN_FREE_MB="1")
        with mock.patch.object(common, "CAPPED", fake), mock.patch.object(common, "memfree_mb", return_value=2):
            r = common.run_capped(["sim", Path("a b")], env={"KEY": "v"})
            self.assertEqual((r.returncode, r.stdout, r.stderr), (3, "5G|/run/me|v|sim a b\n", "no\n"))
            self.assertTrue(common.run_capped(["x"], cap="1G").stdout.startswith("1G|"))
        with mock.patch.object(common, "CAPPED", fake), mock.patch.object(common, "memfree_mb", return_value=0):
            with self.assertRaises(common.LoopError):
                common.run_capped(["sim"])
            self.assertEqual(common.run_capped(["sim"], check_mem=False).returncode, 3)

    def test_plain_command(self):
        say = [sys.executable, "-c", "import sys; print(sys.stdin.read()); sys.exit('bad')"]
        with self.assertRaises(common.LoopError) as e:
            common.run_plain(say, input="text")
        self.assertEqual(e.exception.code, 5)
        for part in ("command failed (1)", "text", "bad"):
            self.assertIn(part, str(e.exception))
        self.assertEqual(common.run_plain(say, input="text", check=False).stdout, "text\n")

    def test_json_and_hash(self):
        f = self.tmp / "a.json"
        f.write_text('{"a": [1]}')
        self.assertEqual(common.read_json(f), {"a": [1]})
        self.assertEqual(common.sha256_file(f), common.sha256_bytes(b'{"a": [1]}'))


class Repository(Folder):
    def setUp(self):
        super().setUp()
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "work")
        (self.repo / "a.txt").write_text("one\n")
        self.git("add", "a.txt")
        self.git("commit", "-q", "-m", "a")

    def git(self, *args):
        who = ["-c", "user.name=t", "-c", "user.email=t@example.org", "-c", "commit.gpgsign=false"]
        subprocess.run(["git", *who, *args], cwd=self.repo, check=True, capture_output=True)

    def test_git(self):
        head = common.git("rev-parse", "HEAD", cwd=self.repo)
        self.assertRegex(head, r"^[0-9a-f]{40}$")
        self.assertEqual(common.git("rev-parse", "--verify", "-q", "nothing", cwd=self.repo, check=False), "")
        with self.assertRaises(common.LoopError) as e:
            common.git("rev-parse", "--verify", "nothing", cwd=self.repo)
        self.assertEqual(e.exception.code, 5)
        self.assertIn("git rev-parse --verify nothing failed", str(e.exception))

    def test_export_is_the_commit_without_later_edits(self):
        (self.repo / "a.txt").write_text("edited\n")
        dest = self.tmp / "out" / "copy"
        common.export_repo(self.repo, "HEAD", dest)
        self.assertEqual({p.name: p.read_text() for p in dest.iterdir()}, {"a.txt": "one\n"})
        with redirect_stderr(io.StringIO()), self.assertRaises(common.LoopError) as e:
            common.export_repo(self.repo, "0" * 40, self.tmp / "none")
        self.assertEqual(e.exception.code, 5)

    def test_main_branch_prefers_upstream(self):
        self.assertIsNone(checkout.main_ref(self.repo))
        for ref, name in (("heads", "main"), ("remotes", "origin/main"), ("remotes", "upstream/main")):
            self.git("update-ref", f"refs/{ref}/{name}", "HEAD")
            self.assertEqual(checkout.main_ref(self.repo), name)


class Paths(Folder):
    def test_symlinked_folder_has_both_spellings(self):
        (self.tmp / "real" / "ws").mkdir(parents=True)
        (self.tmp / "link").symlink_to(self.tmp / "real")
        ws = self.tmp / "link" / "ws"
        got = paths.path_aliases(ws)
        self.assertIn(str(ws), got)
        self.assertIn(str(self.tmp / "real" / "ws"), got)
        self.assertEqual(got, sorted(got, key=len, reverse=True))  # a short spelling never cuts a longer one

    def test_a_folder_that_cannot_be_resolved_is_left_out(self):
        real_resolve = Path.resolve

        def resolve(p, strict=False):
            if p.name == "broken":
                raise OSError("too many links")
            return real_resolve(p, strict)

        self.env(TMPDIR=str(self.tmp / "broken"))
        with mock.patch.object(Path, "resolve", resolve):
            got = paths.path_aliases(self.tmp)
        self.assertIn(str(self.tmp), got)
        self.assertFalse([p for p in got if "broken" in p])


class Inputs(Folder):
    def test_what_a_kept_run_depends_on(self):
        for f in ("cases/a.txt", "sim/tools/run", "sim/version.json", "conf/x.cfg", "extra.txt", "unused.txt"):
            (self.tmp / f).parent.mkdir(parents=True, exist_ok=True)
            (self.tmp / f).write_text("1")
        self.env(PJL_VERSION=None, PYTHONPATH=None)

        def now():
            return inputs.digest(self.tmp, ["sim/tools/run --config=conf"], ["extra.txt"])

        last = now()
        self.assertEqual(now(), last)
        (self.tmp / "unused.txt").write_text("2")
        self.assertEqual(now(), last)
        for f in ("cases/a.txt", "sim/tools/run", "sim/version.json", "conf/x.cfg", "extra.txt"):
            (self.tmp / f).write_text("2")
            self.assertNotEqual(now(), last, f)
            last = now()
        self.env(PYTHONPATH="/other")
        self.assertNotEqual(now(), last)


class Credentials(unittest.TestCase):
    def test_each_kind_is_removed_and_named(self):
        token, key = "ghp_" + "a" * 36, "AKIA" + "B" * 16
        text, kinds = leaks.redact(f"push with {token}, then {key}.")
        self.assertEqual(text, "push with <removed: GitHub token>, then <removed: AWS access key>.")
        self.assertEqual(kinds, ["GitHub token", "AWS access key"])

    def test_part_of_a_longer_word_stays(self):
        text = "x" + "AKIA" + "B" * 16
        self.assertEqual(leaks.redact(text), (text, []))


if __name__ == "__main__":
    unittest.main()
