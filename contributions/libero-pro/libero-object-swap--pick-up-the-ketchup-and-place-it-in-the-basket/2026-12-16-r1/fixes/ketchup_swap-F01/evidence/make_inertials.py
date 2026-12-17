"""Turn the Franka inertials (franka_inertials.txt) into MJCF <inertial> attributes in robosuite's body frames.
Links: robosuite's link frames are Franka's (kinematics.yaml joint origins = robot.xml body pos/quat): copied.
Hand: robosuite's right_gripper frame is Franka's hand frame rotated by -90 deg about z (the hand meshes carry
quat Rz(+90) in right_gripper), so v_gripper = Rz(+90) v_hand. Left finger: robosuite's leftfinger frame has
Franka's leftfinger orientation (Rz(-90) * Rz(+90)) and its mesh has no offset: copied. Right finger: Franka's
rightfinger frame is the left one's turned by pi about z (finger mesh geoms carry quat 0 0 0 1 in robosuite's
rightfinger), so v_rightfinger_robosuite = Rz(pi) v_franka. MJCF fullinertia order: Ixx Iyy Izz Ixy Ixz Iyz; products of inertia negated (see below)."""
import sys
import numpy as np

def Rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

rows = {}
for ln in open(sys.argv[1]):
    if ln.startswith("#") or not ln.strip():
        continue
    name, xyz, mass, I = [x.strip() for x in ln.split("|")]
    ixx, ixy, ixz, iyy, iyz, izz = map(float, I.split())
    # Franka's files give the products of inertia as +integral(x y dm) (CAD convention): checked against each link's
    # own mesh in sign_check.py (cos +1.00 only after negation; with the raw signs link4 violates A + B >= C).
    # MJCF fullinertia wants the tensor elements, -integral(x y dm): negate.
    rows[name] = (np.array(list(map(float, xyz.split()))), float(mass),
                  np.array([[ixx, -ixy, -ixz], [-ixy, iyy, -iyz], [-ixz, -iyz, izz]]))

def fmt(v):
    return "%.10g" % (0.0 if abs(v) < 1e-15 else v)

def attr(p, m, I, R=np.eye(3)):
    p, I = R @ p, R @ I @ R.T
    full = [I[0, 0], I[1, 1], I[2, 2], I[0, 1], I[0, 2], I[1, 2]]
    ev = np.linalg.eigvalsh(I)
    if not (ev.min() > 0 and ev.max() <= ev.sum() - ev.max()):
        print("  # principal moments %s violate the triangle inequality by %.3g" % (ev, ev.max() - (ev.sum() - ev.max())))
    return 'pos="%s" mass="%s" fullinertia="%s"' % (" ".join(fmt(x) for x in p), fmt(m), " ".join(fmt(x) for x in full))

for n in ["link0", "link1", "link2", "link3", "link4", "link5", "link6", "link7"]:
    print(n, attr(*rows[n]))
print("right_gripper", attr(*rows["hand"], R=Rz(np.pi / 2)))
print("leftfinger", attr(*rows["leftfinger"]))
print("rightfinger", attr(*rows["leftfinger"], R=Rz(np.pi)))
