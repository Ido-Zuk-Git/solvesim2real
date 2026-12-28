#!/usr/bin/env bash
# videos.sh AS_IS_RUN FIXED_RUN GOOD_GRIP_LOG OUTDIR
export PJL_CAP_MODE=none MUJOCO_GL=cgl
python3 sim/tools/video.py "$1" "$2" --out "$4/key.mp4" --cam side --t0 10.2 --t1 11.72 --slow 4 --labels "as is" "fixed"
python3 sim/tools/video.py "$3" --out "$4/good_grip.mp4" --cam side --t0 11 --t1 15.7 --slow 2 --labels "fixed knob, square grip"
