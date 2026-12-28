#!/bin/bash
# suite.sh PINNED_EXPORT: upstream's tests that can run here, before and after (assets linked into the suite's checkouts by link_assets.py)
PY=$(python3 sim/tools/run.py --python); MUJOCO_GL=disabled PYTHONPATH=$1 python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/open_fridge-F01 --against 8471065f52d088a0070d310c0d6ed599d099089e --py $PY --tests tests --args="-q --continue-on-collection-errors --ignore=tests/test_dataset_playback.py --ignore=tests/test_tasks_validity.py --ignore=tests/test_novel_instruction.py"
