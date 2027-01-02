"""Tests for the robosuite-lift example tools (run.py export cache & stdout hygiene, rlr_log streaming & metadata)."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
import zlib
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
EXAMPLE_DIR = ROOT / "frameworks" / "physicist-judge-loop" / "examples" / "robosuite-lift"
RUN_PY = EXAMPLE_DIR / "run.py"
RLR_LOG_PY = EXAMPLE_DIR / "lib" / "rlr_log.py"
PJL_DIR = ROOT / "frameworks" / "physicist-judge-loop"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _init_sim_repo(repo: Path) -> str:
    """Create a tiny git repo with a fake simulator package and return its HEAD sha."""
    pkg = repo / "fakepkg"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(
        'import os\nprint("NOISY_IMPORT_PY_STDOUT")\nos.write(1, b"NOISY_IMPORT_FD1\\n")\nVALUE = 1\n',
        encoding="utf-8",
    )
    (pkg / "helper.py").write_text("X = 10\n", encoding="utf-8")
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True, env=env)
    subprocess.run(["git", "add", "."], cwd=repo, check=True, env=env)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=repo, check=True, env=env)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, text=True, capture_output=True).stdout.strip()


def _make_diff(path: Path) -> Path:
    path.write_text(
        "diff --git a/fakepkg/helper.py b/fakepkg/helper.py\n"
        "--- a/fakepkg/helper.py\n"
        "+++ b/fakepkg/helper.py\n"
        "@@ -1 +1 @@\n"
        "-X = 10\n"
        "+X = 42\n",
        encoding="utf-8",
    )
    return path


class TestExampleRunExportCache(unittest.TestCase):
    def setUp(self) -> None:
        self.td = Path(tempfile.mkdtemp(prefix="pjl-example-test-"))
        self.repo = self.td / "sim_repo"
        self.commit = _init_sim_repo(self.repo)
        self.exports = self.td / "exports"
        self.run_mod = _load_module("test_example_run_mod", RUN_PY)
        self.v = {
            "repo": str(self.repo),
            "branch": "main",
            "commit": self.commit,
            "commit_date": "2026-01-01",
            "engine_version": "1.0.0",
            "python": Path(sys.executable),
            "clone": self.repo,
            "baseline": self.td / "baseline.json",
            "package": "fakepkg",
            "engine": "fakeeng",
            "file": self.td / "version.json",
        }
        self.diff = _make_diff(self.td / "fix.diff")

    def tearDown(self) -> None:
        self.run_mod._safe_rmtree(self.td)

    def test_corrupt_unsealed_plain_export_is_rebuilt(self) -> None:
        with mock.patch.dict(os.environ, {"PJL_TMP": str(self.exports)}):
            plain = self.run_mod.get_export(self.v, None, None)
            target = plain / "fakepkg" / "helper.py"
            self.assertEqual(target.stat().st_mode & 0o222, 0)

            # Simulate the #180/#188 hazard: writable files under a read-only marker in plain export.
            target.chmod(target.stat().st_mode | 0o200)
            self.assertNotEqual(target.stat().st_mode & 0o222, 0)
            self.assertEqual((plain / self.run_mod.MARKER).stat().st_mode & 0o222, 0)

            patched = self.run_mod.get_export(self.v, None, self.diff)
            self.assertTrue((patched / "fakepkg" / "__init__.py").is_file())
            self.assertEqual((patched / "fakepkg" / "helper.py").read_text(encoding="utf-8"), "X = 42\n")
            # Plain export was detected as unsealed and rebuilt read-only.
            self.assertEqual((plain / "fakepkg" / "helper.py").stat().st_mode & 0o222, 0)

    def test_empty_skeleton_patched_export_is_rebuilt(self) -> None:
        with mock.patch.dict(os.environ, {"PJL_TMP": str(self.exports)}):
            lc = self.run_mod.load("pjl_loop_common", PJL_DIR / "lib" / "common.py")
            kd = lc.sha256_file(self.diff)[:16]
            skeleton = self.exports / f"fakepkg-{self.commit[:12]}-pinned-{kd}"
            (skeleton / "fakepkg").mkdir(parents=True)
            (skeleton / self.run_mod.MARKER).write_text(self.commit + "\n", encoding="utf-8")
            (skeleton / self.run_mod.MARKER).chmod(0o444)

            patched = self.run_mod.get_export(self.v, None, self.diff)
            self.assertEqual(patched, skeleton)
            self.assertEqual((patched / "fakepkg" / "helper.py").read_text(encoding="utf-8"), "X = 42\n")

    def test_safe_rmtree_preserves_sealed_plain_when_hardlinked(self) -> None:
        with mock.patch.dict(os.environ, {"PJL_TMP": str(self.exports)}):
            plain = self.run_mod.get_export(self.v, None, None)
            patched = self.run_mod.get_export(self.v, None, self.diff)
            # __init__.py was not touched by the diff, so it is hard-linked to plain.
            self.assertEqual(
                (plain / "fakepkg" / "__init__.py").stat().st_ino,
                (patched / "fakepkg" / "__init__.py").stat().st_ino,
            )
            self.run_mod._safe_rmtree(patched)
            self.assertFalse(patched.exists())
            # Unlinking never chmod-ed the shared inode, so plain remains sealed.
            self.assertEqual((plain / "fakepkg" / "__init__.py").stat().st_mode & 0o222, 0)

    def test_legacy_unsealed_plain_export_without_manifest_is_rebuilt(self) -> None:
        with mock.patch.dict(os.environ, {"PJL_TMP": str(self.exports)}):
            plain = self.run_mod.get_export(self.v, None, None)
            # Simulate an older cached plain export (no manifest) with writable files under a read-only marker.
            (plain / self.run_mod.MANIFEST).unlink()
            target = plain / "fakepkg" / "helper.py"
            target.chmod(target.stat().st_mode | 0o200)

            patched = self.run_mod.get_export(self.v, None, self.diff)
            self.assertTrue((plain / self.run_mod.MANIFEST).is_file())
            self.assertEqual((plain / "fakepkg" / "helper.py").stat().st_mode & 0o222, 0)
            self.assertEqual((patched / "fakepkg" / "helper.py").read_text(encoding="utf-8"), "X = 42\n")

    def test_tampered_patched_export_file_triggers_rebuild(self) -> None:
        with mock.patch.dict(os.environ, {"PJL_TMP": str(self.exports)}):
            patched = self.run_mod.get_export(self.v, None, self.diff)
            plain = self.run_mod.get_export(self.v, None, None)
            orig_init = (patched / "fakepkg" / "__init__.py").read_text(encoding="utf-8")

            # Tamper with a hard-linked file inside the patched export (chmod + edit).
            hl = patched / "fakepkg" / "__init__.py"
            hl.chmod(hl.stat().st_mode | 0o200)
            hl.write_text("# TAMPERED HARDLINK\n", encoding="utf-8")

            rebuilt = self.run_mod.get_export(self.v, None, self.diff)
            self.assertEqual((rebuilt / "fakepkg" / "__init__.py").read_text(encoding="utf-8"), orig_init)
            self.assertEqual((rebuilt / "fakepkg" / "__init__.py").stat().st_mode & 0o222, 0)
            self.assertEqual((plain / "fakepkg" / "__init__.py").read_text(encoding="utf-8"), orig_init)
            self.assertEqual((plain / "fakepkg" / "__init__.py").stat().st_mode & 0o222, 0)

            # Tamper with a diff-modified file inside the patched export (chmod + edit).
            mod_file = rebuilt / "fakepkg" / "helper.py"
            mod_file.chmod(mod_file.stat().st_mode | 0o200)
            mod_file.write_text("X = 999\n", encoding="utf-8")

            rebuilt2 = self.run_mod.get_export(self.v, None, self.diff)
            self.assertEqual((rebuilt2 / "fakepkg" / "helper.py").read_text(encoding="utf-8"), "X = 42\n")
            self.assertEqual((rebuilt2 / "fakepkg" / "helper.py").stat().st_mode & 0o222, 0)

    def test_deleted_file_in_patched_export_triggers_rebuild(self) -> None:
        with mock.patch.dict(os.environ, {"PJL_TMP": str(self.exports)}):
            patched = self.run_mod.get_export(self.v, None, self.diff)
            (patched / "fakepkg" / "__init__.py").unlink()
            self.assertFalse((patched / "fakepkg" / "__init__.py").exists())

            rebuilt = self.run_mod.get_export(self.v, None, self.diff)
            self.assertTrue((rebuilt / "fakepkg" / "__init__.py").is_file())
            self.assertEqual((rebuilt / "fakepkg" / "helper.py").read_text(encoding="utf-8"), "X = 42\n")


class TestExampleRunStdoutHygiene(unittest.TestCase):
    def setUp(self) -> None:
        self.td = Path(tempfile.mkdtemp(prefix="pjl-example-stdout-"))
        self.ws = self.td / "ws"
        self.ws.mkdir()
        # Minimal workspace layout with pjl/capped.sh + pjl/lib/common.py and sim/tools/run.py
        (self.ws / "pjl" / "lib").mkdir(parents=True)
        shutil.copy2(PJL_DIR / "capped.sh", self.ws / "pjl" / "capped.sh")
        shutil.copy2(PJL_DIR / "lib" / "common.py", self.ws / "pjl" / "lib" / "common.py")
        (self.ws / "sim" / "tools" / "lib").mkdir(parents=True)
        shutil.copy2(RUN_PY, self.ws / "sim" / "tools" / "run.py")
        shutil.copy2(RLR_LOG_PY, self.ws / "sim" / "tools" / "lib" / "rlr_log.py")

        self.repo = self.ws / "sim" / "fakepkg"
        self.commit = _init_sim_repo(self.repo)
        self.site_extra = self.td / "extra_site"
        self.site_extra.mkdir()
        (self.site_extra / "fakeeng.py").write_text(
            'import os\nprint("NOISY_ENGINE_STDOUT")\nos.write(1, b"NOISY_ENGINE_FD1\\n")\n__version__ = "1.0.0"\n',
            encoding="utf-8",
        )
        # Stub mujoco and numpy so rlr_log can import cleanly during --no-log runs without external deps.
        (self.site_extra / "mujoco.py").write_text(
            "class mjtWarning:\n    __members__ = {}\nclass mjtConstraint:\n    __members__ = {}\n",
            encoding="utf-8",
        )
        (self.site_extra / "numpy.py").write_text("__version__ = '0.0'\n", encoding="utf-8")

        case_dir = self.ws / "cases" / "demo"
        case_dir.mkdir(parents=True)
        (case_dir / "run.py").write_text(
            "import os\n"
            "import fakepkg\n"
            "def run_episode(seed, on_step=None, model_hook=None):\n"
            '    print("NOISY_EPISODE_STDOUT")\n'
            '    os.write(1, b"NOISY_EPISODE_FD1\\n")\n'
            '    return {"state_hash": f"h-{seed}", "sim_file": fakepkg.__file__, "cube_height_mm": 75.0}\n',
            encoding="utf-8",
        )
        (self.ws / "sim" / "version.json").write_text(
            json.dumps(
                {
                    "repo": str(self.repo),
                    "branch": "main",
                    "commit": self.commit,
                    "commit_date": "2026-01-01",
                    "engine_version": "1.0.0",
                    "python": sys.executable,
                    "clone": "sim/fakepkg",
                    "baseline": "sim/baseline.json",
                    "package": "fakepkg",
                    "engine": "fakeeng",
                }
            ),
            encoding="utf-8",
        )

    def tearDown(self) -> None:
        run_mod = _load_module("test_example_run_cleanup", RUN_PY)
        run_mod._safe_rmtree(self.td)

    def test_stdout_is_strictly_one_json_line_despite_noisy_libraries(self) -> None:
        out_dir = self.ws / "out_run"
        env = {
            **os.environ,
            "PJL_CAP_MODE": "none",
            "PJL_MIN_FREE_MB": "0",
            "PJL_SLOT_DIR": str(self.td / "slots"),
            "PJL_TMP": str(self.td / "exports"),
            "PYTHONPATH": str(self.site_extra),
        }
        r = subprocess.run(
            [sys.executable, str(self.ws / "sim" / "tools" / "run.py"), "--seed", "3", "--out", str(out_dir), "--no-log"],
            cwd=self.ws,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        lines = r.stdout.splitlines()
        self.assertEqual(len(lines), 1, msg=f"expected 1 JSON line on stdout, got: {lines!r}")
        rec = json.loads(lines[0])
        self.assertEqual(rec["seed"], 3)
        self.assertEqual(rec["state_hash"], "h-3")
        self.assertEqual(rec["scene_metrics"]["cube_height_mm"], 75.0)
        self.assertIn("wall_s", rec)
        self.assertIn("peak_rss_mb", rec)
        for noisy in (
            "NOISY_IMPORT_PY_STDOUT",
            "NOISY_IMPORT_FD1",
            "NOISY_ENGINE_STDOUT",
            "NOISY_ENGINE_FD1",
            "NOISY_EPISODE_STDOUT",
            "NOISY_EPISODE_FD1",
        ):
            self.assertIn(noisy, r.stderr)
            self.assertNotIn(noisy, r.stdout)


class _FakeArray:
    def __init__(self, shape: tuple[int, ...], dtype: str = "float64", raw: bytes = b"") -> None:
        self.shape = shape
        self.dtype = dtype
        self._raw = raw

    def tobytes(self) -> bytes:
        return self._raw

    def __len__(self) -> int:
        return self.shape[0] if self.shape else 0


class TestExampleLoggerStreamingAndMetadata(unittest.TestCase):
    def setUp(self) -> None:
        self.td = Path(tempfile.mkdtemp(prefix="pjl-example-log-"))
        self.loaded_paths: list[str] = []

        fake_mj = types.ModuleType("mujoco")
        fake_mj.__version__ = "3.9.0"
        fake_mj.mjtWarning = types.SimpleNamespace(__members__={"mjWARN_INERTIA": 0, "mjNWARNING": 1})
        fake_mj.mjtConstraint = types.SimpleNamespace(__members__={"mjCNSTR_EQUALITY": 0, "mjCNSTR_CONTACT_FRICTIONLESS": 4})

        loaded_paths = self.loaded_paths

        class FakeMjModel:
            @staticmethod
            def from_binary_path(path: str):
                with Path(path).open("rb") as fh:
                    data = fh.read()
                loaded_paths.append(path)
                return {"size": len(data), "sha": data[:16]}

        fake_mj.MjModel = FakeMjModel

        fake_np = types.ModuleType("numpy")
        fake_np.__version__ = "2.0.0"
        fake_np.ascontiguousarray = lambda a: a
        fake_np.isfinite = lambda x: True
        fake_np.savez_compressed = lambda path, **arrays: Path(path).write_bytes(b"NPZ")

        self._patcher = mock.patch.dict(sys.modules, {"mujoco": fake_mj, "numpy": fake_np})
        self._patcher.start()
        self.rl = _load_module("test_example_rlr_log_mod", RLR_LOG_PY)

    def tearDown(self) -> None:
        self._patcher.stop()
        shutil.rmtree(self.td, ignore_errors=True)

    def test_compress_and_decompress_stream_in_chunks(self) -> None:
        raw = (b"MUJOCO_MODEL_TEXTURE_BLOCK_" * 12000) + b"END"
        src = self.td / "model.mjb"
        gz = self.td / "model.mjb.gz"
        dst = self.td / "restored.mjb"
        src.write_bytes(raw)

        # Ensure compress_file streams without calling Path.read_bytes on the model file.
        with mock.patch.object(Path, "read_bytes", side_effect=AssertionError("must stream, not read_bytes")):
            self.rl.compress_file(src, gz, chunk_size=16384)
            self.rl.decompress_file(gz, dst, chunk_size=16384)

        self.assertEqual(dst.read_bytes(), raw)
        # zlib format remains compatible with zlib.decompress.
        self.assertEqual(zlib.decompress(gz.read_bytes()), raw)

    def test_decompress_rejects_truncated_stream(self) -> None:
        raw = b"MUJOCO_MODEL_BLOCK_" * 4000
        src = self.td / "model.mjb"
        gz = self.td / "model.mjb.gz"
        trunc = self.td / "truncated.mjb.gz"
        dst = self.td / "out.mjb"
        src.write_bytes(raw)
        self.rl.compress_file(src, gz, chunk_size=4096)

        compressed = gz.read_bytes()
        # Chop off the last 12 bytes (Adler-32 trailer and final deflate block) to form a truncated stream.
        trunc.write_bytes(compressed[:-12])
        with self.assertRaises(zlib.error):
            self.rl.decompress_file(trunc, dst, chunk_size=4096)
        self.assertFalse(dst.exists())

    def test_decompress_bounds_output_chunk_size_on_zeros(self) -> None:
        # 2 MiB of zeros compresses to ~2 KiB (< 1 chunk), so unbounded decompress() would allocate 2 MiB at once.
        raw = b"\x00" * (2 * 1024 * 1024)
        src = self.td / "zeros.mjb"
        gz = self.td / "zeros.mjb.gz"
        dst = self.td / "zeros_out.mjb"
        src.write_bytes(raw)
        chunk_size = 16384
        self.rl.compress_file(src, gz, chunk_size=chunk_size)
        self.assertLess(gz.stat().st_size, chunk_size)

        write_sizes: list[int] = []
        orig_open = Path.open

        class _TrackingWriter:
            def __init__(self, fh) -> None:
                self._fh = fh

            def write(self, data: bytes) -> int:
                write_sizes.append(len(data))
                return self._fh.write(data)

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                return self._fh.__exit__(*exc)

        def _wrapped_open(path_self: Path, mode="r", *args, **kwargs):
            fh = orig_open(path_self, mode, *args, **kwargs)
            if path_self == dst and "w" in mode:
                return _TrackingWriter(fh)
            return fh

        with mock.patch.object(Path, "open", _wrapped_open):
            self.rl.decompress_file(gz, dst, chunk_size=chunk_size)

        self.assertEqual(dst.read_bytes(), raw)
        self.assertGreater(len(write_sizes), 100)
        self.assertLessEqual(max(write_sizes), chunk_size)

    def test_load_model_streams_mjb_gz(self) -> None:
        raw = b"FAKE_MJB_BINARY_" * 5000
        mjb = self.td / "seed_0001.mjb"
        gz = self.td / "seed_0001.mjb.gz"
        src = self.td / "src.mjb"
        src.write_bytes(raw)
        self.rl.compress_file(src, gz, chunk_size=4096)

        fake_log = types.SimpleNamespace(mjb_path=mjb)
        with mock.patch.object(Path, "read_bytes", side_effect=AssertionError("must stream, not read_bytes")):
            model = self.rl.load_model(fake_log)
        self.assertEqual(model["size"], len(raw))
        self.assertEqual(model["sha"], raw[:16])

    def test_describe_arrays_and_phase_names(self) -> None:
        self.assertEqual(self.rl.PHASE_NAMES, {"0": "replay", "1": "hold"})
        sample = {
            "time": _FakeArray((10,), "float64"),
            "phase": _FakeArray((10,), "int8"),
            "qpos": _FakeArray((10, 16), "float64"),
            "contact_force": _FakeArray((4, 6), "float64"),
            "mech_energy": _FakeArray((10,), "float64"),
            "custom_extra": _FakeArray((10, 2), "float32"),
        }
        desc = self.rl.describe_arrays(sample)
        self.assertEqual(desc["time"], {"shape": [10], "dtype": "float64", "units": "s"})
        self.assertEqual(desc["qpos"], {"shape": [10, 16], "dtype": "float64", "units": self.rl.ARRAY_UNITS["qpos"]})
        self.assertEqual(desc["contact_force"]["shape"], [4, 6])
        self.assertIn("N", desc["contact_force"]["units"])
        self.assertEqual(desc["mech_energy"]["units"], "J")
        self.assertEqual(desc["custom_extra"]["units"], "unknown")
        # Every STATE_ARRAY must have a known unit mapping.
        for name in self.rl.STATE_ARRAYS:
            self.assertIn(name, self.rl.ARRAY_UNITS)

    def test_run_and_log_writes_arrays_phase_names_and_streams_model(self) -> None:
        fake_arrays = {
            "time": _FakeArray((2,), "float64", b"0123456789abcdef"),
            "phase": _FakeArray((2,), "int8", b"\x00\x01"),
            "mech_energy": _FakeArray((2,), "float64", b"0123456789abcdef"),
        }

        class FakeLogger:
            def __init__(self, key_bodies=None, energy_flag=False, model_path=None) -> None:
                self.model_path = model_path
                self.m = types.SimpleNamespace(opt=types.SimpleNamespace(timestep=0.002, iterations=50), geom_bodyid=[0, 1])
                self.static = types.SimpleNamespace(tolist=lambda: [True, False])
                self.grav = [0.0, 0.0, -9.81]
                self.controller = {"robot0.arm": {"class": "OSC"}}

            def model_hook(self, env) -> None:
                if self.model_path is not None:
                    Path(self.model_path).parent.mkdir(parents=True, exist_ok=True)
                    Path(self.model_path).write_bytes(b"COMPILED_MJB_DATA" * 1000)

            def on_step(self, env, k, phase) -> None:
                pass

            def finalize(self):
                return fake_arrays

            def names(self):
                return {"body": ["world", "cube"], "geom": ["g0", "g1"]}

        class FakeCase:
            __file__ = "cases/demo/run.py"

            @staticmethod
            def run_episode(seed, on_step=None, model_hook=None):
                model_hook(None)
                return {"state_hash": "abc123", "cube_height_mm": 60.0}

        with (
            mock.patch.object(self.rl, "Logger", FakeLogger),
            mock.patch.object(self.rl, "geom_char_size", return_value=[0.1, 0.2]),
            mock.patch.object(
                self.rl,
                "driven_bodies",
                return_value=types.SimpleNamespace(astype=lambda _: types.SimpleNamespace(tolist=lambda: [False, True])),
            ),
        ):
            _, meta = self.rl.run_and_log(FakeCase, 7, self.td / "run_out", save=True)

        self.assertEqual(meta["phase_names"], {"0": "replay", "1": "hold"})
        self.assertEqual(meta["arrays"]["time"], {"shape": [2], "dtype": "float64", "units": "s"})
        self.assertEqual(meta["arrays"]["mech_energy"], {"shape": [2], "dtype": "float64", "units": "J"})
        npz, js, mjb = self.rl.log_paths(self.td / "run_out", 7)
        self.assertTrue(npz.is_file())
        self.assertTrue(js.is_file())
        self.assertFalse(mjb.exists())
        gz = Path(str(mjb) + ".gz")
        self.assertTrue(gz.is_file())
        self.assertEqual(zlib.decompress(gz.read_bytes()), b"COMPILED_MJB_DATA" * 1000)
        saved_meta = json.loads(js.read_text(encoding="utf-8"))
        self.assertEqual(saved_meta["phase_names"], {"0": "replay", "1": "hold"})
        self.assertIn("arrays", saved_meta)


if __name__ == "__main__":
    unittest.main()
