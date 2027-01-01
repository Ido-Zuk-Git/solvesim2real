"""source_lines.py OUT.txt: every line of the pinned simulator that sets or describes the Panda hand's squeeze."""
import re, sys
from pathlib import Path
R = Path("sim/robosuite"); out = []
def show(f, pat):
    for n, l in enumerate((R / f).read_text(errors="replace").splitlines(), 1):
        if re.search(pat, l): out.append(f"{f}:{n}: {l.strip()}")
show("robosuite/models/assets/grippers/panda_gripper.xml", r"<position|finger_joint[12]\" pos")
show("robosuite/models/assets/grippers/rethink_gripper.xml", r"<position")
show("robosuite/models/grippers/panda_gripper.py", r"clip|speed|return 0")
out.append("--- documentation (docs/, README): lines that name a grip force, grasp force, forcerange, or the hand's 20 N")
n0 = len(out)
for p in sorted(list((R / "docs").rglob("*.rst")) + list((R / "docs").rglob("*.md")) + [R / "README.md"]):
    for n, l in enumerate(p.read_text(errors="replace").splitlines(), 1):
        if re.search(r"grip\w* force|grasp\w* force|force of the grip|forcerange|\b20 ?N\b|Franka Hand", l, re.I): out.append(f"{p.relative_to(R)}:{n}: {l.strip()[:200]}")
if len(out) == n0: out.append("none")
Path(sys.argv[1]).write_text("\n".join(out) + "\n"); print("\n".join(out))
