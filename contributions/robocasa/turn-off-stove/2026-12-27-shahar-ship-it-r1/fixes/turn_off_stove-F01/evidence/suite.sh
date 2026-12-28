#!/usr/bin/env bash
# suite.sh PIN REV: RoboCasa's own tests on both versions; the checkouts get links to the downloaded assets, which git does not hold
export PJL_CAP_MODE=none MUJOCO_GL=disabled PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$PWD/sim/robosuite; U=pjl/fixes/runs/robocasa; PY=$PWD/sim/env-5ce6643f3092/bin/python
for r in "$1" "$2"; do
  d=pjl/cache/trees/$(git -C $U rev-parse "$r^{tree}" | cut -c1-16)
  [ -d "$d/.git" ] || { git clone -q --no-checkout "$PWD/$U" "$d" && git -C "$d" checkout -q --detach "$(git -C $U rev-parse "$r")"; }
  git -C sim/robocasa ls-files -o -i --exclude-standard --directory robocasa/models/assets | while read -r f; do f=${f%/}; [ -e "$d/$f" ] || { mkdir -p "$d/$(dirname "$f")"; ln -s "$PWD/sim/robocasa/$f" "$d/$f"; }; done
done
python3 pjl/suite.py --repo $U --rev "$2" --against "$1" --py $PY --tests tests --idle-min 90
