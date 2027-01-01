#!/bin/bash
# survey.sh OUTDIR LABEL=TREE [LABEL=TREE ...]: grasp_env.py on every environment below, 4 at a time. OUTDIR/<label>/<env>_<robot>_<seed>.json
D=$(dirname "$0"); O=$1; shift
for lt in "$@"; do l=${lt%%=*}; t=${lt#*=}; mkdir -p "$O/$l"
 for s in 0 1 2; do for e in Lift Stack PickPlaceCan PickPlaceMilk PickPlaceBread PickPlaceCereal NutAssemblySquare NutAssemblyRound Door ToolHang TwoArmLift TwoArmHandover; do echo "$t $e Panda $s $O/$l"; done; done
 for er in "Lift Sawyer" "Lift UR5e" "Lift IIWA" "Lift Jaco" "Lift Kinova3" "Lift XArm7" "NutAssemblySquare Sawyer" "Door UR5e" "TwoArmLift Baxter" "Wipe Panda"; do echo "$t $er 0 $O/$l"; done
done | xargs -P 4 -L 1 bash -c 'bash '"$D"'/py.sh $0 '"$D"'/grasp_env.py $1 $2 $3 $4/$1_$2_$3.json > $4/$1_$2_$3.log 2>&1 || echo "FAILED $4 $1 $2 $3: $(tail -1 $4/$1_$2_$3.log)"'
