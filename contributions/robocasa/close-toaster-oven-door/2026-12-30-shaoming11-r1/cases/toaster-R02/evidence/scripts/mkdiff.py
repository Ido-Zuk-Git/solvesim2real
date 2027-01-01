# Write a diff of panda_gripper.xml that sets the sliding friction of the hand, finger and pad collision geoms (torsional
# and rolling kept at their present effective values) and priority="1", so that a contact pair takes the gripper's values.
# usage: python3 mkdiff.py CLONE OUT.diff HAND FINGER PAD   ("-": leave that geom as it is)
import subprocess, sys

clone, out = sys.argv[1], sys.argv[2]
h, f, p = sys.argv[3:6]
path = f"{clone}/robosuite/models/assets/grippers/panda_gripper.xml"
subprocess.run(["git", "-C", clone, "reset", "-q", "--hard", "pjl-base"], check=True)
s = open(path).read()
rep = [
    ('mesh="hand"  group="0" name="hand_collision"/>',
     f'mesh="hand"  group="0" friction="{h} 0.005 0.0001" priority="1" name="hand_collision"/>'),
    ('friction="1 0.005 0.0001" condim="4" mesh="finger"', f'friction="{f} 0.005 0.0001" priority="1" condim="4" mesh="finger"'),
    ('friction = "2 0.05 0.0001" conaffinity', f'friction = "{p} 0.05 0.0001" priority="1" conaffinity'),
]
for (a, b), v in zip(rep, (h, f, p)):
    if v == "-":
        continue
    n = s.count(a)
    assert n == (1 if "hand" in a else 2), (a, n)
    s = s.replace(a, b)
open(path, "w").write(s)
subprocess.run(["git", "-C", clone, "add", "-A"], check=True)
d = subprocess.run(["git", "-C", clone, "diff", "--cached", "pjl-base"], check=True, capture_output=True, text=True).stdout
open(out, "w").write(d)
subprocess.run(["git", "-C", clone, "reset", "-q", "--hard", "pjl-base"], check=True)
print(out, len(d.splitlines()), "lines")
