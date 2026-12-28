# survey_all.sh EXPORT_AS_IS EXPORT_FIXED OUTDIR PY : the environments of ## generality on both versions, one after the other
set -e; S=$(dirname "$0"); O=$3; PY=$4; mkdir -p $O
WITH="Lift:Panda Stack:Panda PickPlace:Panda NutAssemblySquare:Panda Door:Panda ToolHang:Panda Lift:PandaOmron TwoArmLift:Panda+Panda TwoArmHandover:Panda+Panda Lift:Sawyer:PandaGripper Lift:UR5e:PandaGripper"
WITHOUT="Lift:Sawyer Lift:UR5e Lift:Kinova3 Lift:IIWA Lift:Jaco Lift:XArm7 TwoArmLift:Baxter Wipe:Panda Lift:Tiago Lift:SpotWithArmFloating Stack:Panda:RethinkGripper Lift:Panda:Robotiq140Gripper Lift:Panda:RobotiqThreeFingerGripper Door:Panda:SuctionGripper"
for v in as_is fixed; do [ $v = as_is ] && E=$1 || E=$2
  for g in with without; do [ $g = with ] && L=$WITH || L=$WITHOUT
    PYTHONPATH=$E $PY $S/survey.py $E $O/${g}_$v.json $L 2>&1 | grep -v "robosuite " ; done; done
$PY - $O <<'P'
import json,sys
o=sys.argv[1]; r={k:json.load(open(f"{o}/{k}.json")) for k in("with_as_is","with_fixed","without_as_is","without_fixed")}
f=lambda x:"; ".join(f"start {h['close_start_s']} s, {h['close_mm_s']} mm/s, offset {h['offset_max_mm']} mm" for h in x["hands"])
print("| environment with a Franka hand | as is | with the fix | warnings |\n|---|---|---|---|")
for k in r["with_as_is"]: a,b=r["with_as_is"][k],r["with_fixed"][k]; print(f"| {k} | {f(a)} | {f(b)} | {a['warnings']} / {b['warnings']} |")
print("\n| environment without one | state hash as is | with the fix | |\n|---|---|---|---|")
for k in r["without_as_is"]: a,b=r["without_as_is"][k],r["without_fixed"][k]; print(f"| {k} | {a['state_hash']} | {b['state_hash']} | {'identical' if a['state_hash']==b['state_hash'] else 'DIFFERENT'} |")
P
