"""Free gap between the fingertip pads for every pair of finger slots of the real gripper (standard_narrow + half_round_tip, inner grasp).
Real: finger offset = (slot-1)*9.5 - 11 mm, travel 0..20.833 mm (rethink_electric_gripper.xacro). Pad face in finger frame: pad centre
17.25-4.7 mm, half thickness 4.0 mm (robosuite rethink_gripper.xml, l_fingerpad_g0). Simulated finger offset: 10 mm."""
F, T, BAR = 17.25-4.7-4.0, 20.833, 20.0
off = lambda s: (s-1)*9.5-11
print("slots  closed_gap  open_gap  mm   can grip a 20 mm bar")
for l in range(1,5):
    for r in range(l,5):
        c = max(0, off(l)+off(r)+2*F); o = max(0, off(l)+off(r)+2*F+2*T)
        print(f"{l}+{r}    {c:6.1f}     {o:6.1f}        {'yes' if c < BAR < o else 'no'}")
g = lambda q: 2*(10+q+F)
for n,q in (("sim closed stop",-11.5),("sim commanded open, as is",11.5),("sim joint stop / Scout's correction",20.833),("slot-2 open",9.333)):
    print(f"{n}: joint {q} mm -> gap {g(q):.1f} mm")
print(f"stroke of the gap: real {2*T:.1f}; sim as is {g(11.5)-g(-11.5):.1f}; Scout's correction {g(20.833)-g(-11.5):.1f} mm")
print(f"any real hand that closes on a {BAR:.0f} mm bar opens to at most {BAR+2*T:.1f} mm = joint {(BAR+2*T)/2-10-F:.2f} mm in the simulated frame")
