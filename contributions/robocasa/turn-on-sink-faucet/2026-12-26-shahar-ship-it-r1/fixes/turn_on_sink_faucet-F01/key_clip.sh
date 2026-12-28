#!/bin/bash
# key_clip.sh (copy of the case script, label "fixed") OUT.mp4 AS_IS FIXED WORKDIR [CAM]: both runs from 12.1 s at half speed, side by side; the corrected run ends when the
# water runs (13.10 s) and its last frame is then held while the run as is goes on to 15.4 s.
set -e
mkdir -p "$4"; CAM=${5:-top}
python3 sim/tools/video.py "$2" --out "$4/l.mp4" --cam $CAM --t0 12.1 --t1 15.4 --slow 2 --labels "as is"
python3 sim/tools/video.py "$3" --out "$4/r.mp4" --cam $CAM --t0 12.1 --t1 15.4 --slow 2 --labels "fixed"
${PJL_FFMPEG:-ffmpeg} -y -loglevel error -i "$4/l.mp4" -i "$4/r.mp4" -filter_complex "[1:v]tpad=stop_mode=clone:stop_duration=10[r];[0:v][r]hstack=inputs=2:shortest=1" -c:v libx264 -pix_fmt yuv420p -movflags +faststart "$1"
