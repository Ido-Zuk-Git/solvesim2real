"""tools/realism: the comparison, the reading of a model and the report, with a made-up simulator."""

import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

DIR = Path(__file__).resolve().parent.parent / "tools" / "realism"
spec = importlib.util.spec_from_file_location("realism", DIR / "realism.py")
realism = importlib.util.module_from_spec(spec)
spec.loader.exec_module(realism)

IDENTITY = [1, 0, 0, 0, 1, 0, 0, 0, 1]


def fake_model():
    """world, a table, a can of 16 g (a drawn geom, and a colliding one two bodies down), a robot, a body without geoms."""
    names = ["world", "table", "can", "robot0_base", "empty", "lid", "knob"]
    model = types.SimpleNamespace(
        nbody=7,
        ngeom=4,
        body_parentid=[0, 0, 0, 0, 0, 2, 5],
        body_subtreemass=[0, 32.0, 0.016, 5.0, 0, 0, 0],
        geom_bodyid=[1, 6, 2, 3],
        geom_contype=[1, 1, 0, 1],
        geom_conaffinity=[1, 1, 0, 1],
        geom_friction=[[1.0], [0.95], [3.0], [2.0]],
        geom_aabb=[[0, 0, 0, 0.4, 0.4, 0.025], [0, 0, 0, 0.026, 0.026, 0.04], [0, 0, 0, 1, 1, 1], [0, 0, 0, 1, 1, 1]],
    )
    data = types.SimpleNamespace(xmat=[IDENTITY] * 7, xpos=[[0, 0, 0]] * 7, geom_xmat=[IDENTITY] * 4, geom_xpos=[[0, 0, 0]] * 4)
    mujoco = types.SimpleNamespace(
        mjtObj=types.SimpleNamespace(mjOBJ_BODY="body", mjOBJ_GEOM="geom"),
        mj_id2name=lambda m, kind, i: names[i] if kind == "body" else ["", "", "", "finger_pad"][i],
    )
    return mujoco, model, data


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

    def test_dump_reads_the_task_objects(self):
        mujoco, model, data = fake_model()
        sim = types.SimpleNamespace(model=types.SimpleNamespace(_model=model), data=types.SimpleNamespace(_data=data))
        env = types.SimpleNamespace(sim=sim, reset=lambda: None, close=lambda: None)
        robosuite = types.SimpleNamespace(make=lambda name, **kw: env)
        modules = {"mujoco": mujoco, "robosuite": robosuite, "pynput.keyboard": None}  # None: the import fails
        with mock.patch.dict(sys.modules, modules), mock.patch.object(sys, "path", list(sys.path)):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                realism.main(["nowhere", "--env", "Lift", "--seeds", "2"])
        result = json.loads(out.getvalue()[4:])
        self.assertEqual(result["pad_friction"], 2.0)
        self.assertEqual([r["body"] for r in result["rows"]], ["table", "can"])
        can = result["rows"][1]
        self.assertEqual((can["mass_g"], can["size_cm"], can["friction"]), ([16.0, 16.0], [8.0, 5.2, 5.2], 0.95))

    def test_main_reports_the_flagged_first(self):
        row = {"env": "E", "size_cm": [1, 1, 1], "friction": 1.0}
        rows = [{**row, "body": "new", "mass_g": [5, 7]}, {**row, "body": "table", "mass_g": [9]}]
        rows.append({**row, "body": "Can_main", "mass_g": [16]})
        line = "JSON" + json.dumps({"rows": rows, "pad_friction": 2.0})
        done = types.SimpleNamespace(stdout="noise\n" + line + "\n", stderr="")
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "out.json"
            out = io.StringIO()
            run = mock.patch.object(realism.subprocess, "run", return_value=done)
            with run, mock.patch.object(realism, "ENVS", ["E"]), contextlib.redirect_stdout(out):
                realism.main(["nowhere", "--json", str(target)])
            written = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual([o["flag"] for o in written["objects"]], ["light", "unchecked"])
        lines = out.getvalue().splitlines()
        self.assertIn("9.4x, if full", lines[1])
        self.assertIn("5-7", lines[2])

    def test_a_failed_environment_stops_the_run(self):
        done = types.SimpleNamespace(stdout="", stderr="no mujoco")
        with mock.patch.object(realism.subprocess, "run", return_value=done), self.assertRaisesRegex(SystemExit, "no mujoco"):
            realism.run_env("nowhere", "Lift", 1)


if __name__ == "__main__":
    unittest.main()
