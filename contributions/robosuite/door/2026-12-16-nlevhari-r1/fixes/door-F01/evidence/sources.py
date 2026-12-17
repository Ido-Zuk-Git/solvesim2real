"""Fetch immutable reference data, for comparison only. No simulator dependencies."""
import hashlib
from pathlib import Path
import urllib.request

dest = Path(__file__).resolve().parent.parent / "runs" / "sources"
dest.mkdir(exist_ok=True)
commit="7aeeddc449edf8d62b594f9e36a81da53e7796f9"
fer=f"https://raw.githubusercontent.com/frankarobotics/franka_description/{commit}/"
ros="https://raw.githubusercontent.com/frankarobotics/franka_ros/develop/franka_description/robots/common/"
for name,url in dict(arm=fer+"robots/fr3/inertials.yaml", fer_arm=fer+"robots/fer/inertials.yaml", fr_axes=fer+"robots/fr3/kinematics.yaml", hand=fer+"end_effectors/franka_hand/inertials.yaml",
                     axes=fer+"robots/fer/kinematics.yaml", limits=fer+"robots/fer/joint_limits.yaml",
                     fingers=fer+"end_effectors/common/franka_hand.xacro", gaz=ros+"inertial.yaml").items():
    with urllib.request.urlopen(url,timeout=30) as f:
        b=f.read()
    (dest/name).write_bytes(b)
    print(name,hashlib.sha256(b).hexdigest(),url,flush=True)
for trial in ['200_006','300_001','400_001','500_006','600_003']:
    url='https://huggingface.co/datasets/frankzydou/NAD/resolve/88838bce278e381a830a71af83e27dfbb1dac414/data/franka/lift_hold/test/'+trial+'.csv'
    with urllib.request.urlopen(url,timeout=40) as f:
        b=f.read()
    (dest/(trial+'.csv')).write_bytes(b)
    print(trial,hashlib.sha256(b).hexdigest(),url,flush=True)
base='https://raw.githubusercontent.com/marcocognetti/FrankaEmikaPandaDynModel/24d85ce4e648e2e894c832bfeee9b16711eb1a1a/matlab/'
for name in ['time','positions','velocity','torques']:
    url=base+"data/Exciting_Traj/Trajectory_1/rbt_log/exciting_traj_"+name+".txt"
    with urllib.request.urlopen(url,timeout=40) as f:
        b=f.read()
    (dest/name).write_bytes(b)
    print(name,hashlib.sha256(b).hexdigest(),url,flush=True)
