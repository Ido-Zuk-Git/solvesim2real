#!/usr/bin/env bash
# get_assets.sh DIR: the benchmark's public assets for the other X5 tasks used here, and one recorded demonstration of each, at
# the dataset commit of sim/version.json.  Same method as sim/tools/get_assets.sh.
set -euo pipefail
D=$1; WS=$(pwd)
export GIT_LFS_SKIP_SMUDGE=1
[ -d "$D/.git" ] || git clone -q --no-checkout "$WS/sim/hf_assets" "$D"
cd "$D"
git remote set-url origin https://huggingface.co/datasets/RoboDojo-Benchmark/RoboDojo
git lfs install --local >/dev/null
git sparse-checkout set Assets data/RoboDojo
git checkout -q 7289160159f99f9a65d3dc56921b053e14676326
I='Assets/ASSET_VERSION.json,Assets/Background/**,Assets/Room/**,Assets/Sensor/**,Assets/Traj/**,Assets/Robots/x5/**,Assets/Robots/franka/**,Assets/Material/material_0122/**,Assets/Material/material_0564/**,Assets/Object/RoboDojo/Rigid/*charger*/**,Assets/Object/RoboDojo/Rigid/*socket*/**,Assets/Object/RoboDojo/Geometry/camera_stand/**'
for o in block bowl test_tube test_tube_slot t t_cushion checkerboard chessman; do I+=",Assets/Object/RoboDojo/*/$o/**"; done
for t in plug_in_charger stack_blocks stack_bowls insert_tubes push_T play_tic_tac_toe; do
  I+=",Assets/Eval_Layout/RoboDojo/arx_x5/0/${t}_*,data/RoboDojo/$t/arx_x5/data/episode_0000000.hdf5"
done
git -c lfs.concurrenttransfers=8 lfs pull --include="$I" --exclude=""
du -sh Assets data
