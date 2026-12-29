"""Reads, without running it, the joint gains stored in ARX's published X5 library (libarx_x5_src.so).
Usage: arx_gains.py LIBRARY OUT.txt
The addresses are those the constructor arx::x5::ControllerBase::ControllerBase copies from (objdump -dC, version below):
0x320e0 -> member 0x638 and 0x320a0 -> member 0x650; statePositionControl() writes these two members into the fields k_p and
k_d of each joint's command (HybridJointCmd: position, velocity, torque, k_p, k_d)."""
import hashlib
import struct
import sys

b = open(sys.argv[1], "rb").read()
sha = hashlib.sha256(b).hexdigest()
d = lambda a, n=1: [round(x, 6) for x in struct.unpack_from(f"<{n}d", b, a)]
out = [f"sha256 {sha}"]
if sha != "30b0902c4cf0c35084ea7742ff7794629acc72f6f3b514708567564487543fcc":
    out.append("WARNING: another version of the library: the addresses below may not hold")
out += [
    f"position control, joints 1-6: k_p {d(0x320e0, 6)} N m/rad, k_d {d(0x320a0, 6)} N m s/rad",
    f"clamp of packMotorMsg, joints 1-3 (MotorType4): k_p <= {d(0x34ec8)[0]}, k_d <= {d(0x34ed0)[0]}",
    f"clamp of packMotorMsg, joints 4-6 (MotorType2): k_p <= {d(0x34e18)[0]}, k_d <= {d(0x34e20)[0]}",
    f"control period {d(0x32820)[0] / 1e3} ms",
]
open(sys.argv[2], "w").write("\n".join(out) + "\n")
print("\n".join(out))
