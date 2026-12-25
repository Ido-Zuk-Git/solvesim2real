"""demo correction + small harmless changes, as diffs on the base: python3 mkdiffs.py CLONE OUTDIR"""
import subprocess as s, sys
D,O=sys.argv[1:3]
g=lambda *x:s.run(["git","-C",D,*x],check=True,capture_output=True,text=True).stdout
S="assets/robots/sawyer/robot.xml"; G="assets/grippers/rethink_gripper.xml"; Y="robots/manipulators/sawyer_robot.py"
def sub(p,o,w):
    p=f"{D}/robosuite/models/{p}"; t=open(p).read(); assert o in t,o; open(p,"w").write(t.replace(o,w))
excl=lambda:sub(S,"</mujoco>",'  <contact>\n    <exclude body1="right_arm_base_link" body2="right_l0"/>\n  </contact>\n</mujoco>')
A='        super().__init__(xml_path_completion("robots/sawyer/robot.xml"), idn=idn)\n'
attr=lambda at,v:sub(Y,A,A+f'        self.set_joint_attribute(attrib="{at}", values=np.array({[round(x,6) for x in v]}))\n')
F=[5,2,2,.5,1,.5,.5]                      # Rethink's Gazebo friction, N m
P={"none":lambda:None}
for n,k in(("up",1.05),("down",.95)):
    P["arm_"+n]=lambda k=k:attr("armature",[k*5/(i+1) for i in range(7)])
    P["fric_"+n]=lambda k=k:attr("frictionloss",[.1*k]*7)
    P["fin_"+n]=lambda k=k:sub(G,'diaginertia="0.01 0.01 0.01"',f'diaginertia="{.01*k} {.01*k} {.01*k}"')
P["real"]=lambda:attr("frictionloss",F)
for n,k in(("up",1.05),("down",.95)): P["real_"+n]=lambda k=k:attr("frictionloss",[k*x for x in F])
P["gazebo"]=lambda:sub(Y,A,A+"        self.set_joint_attribute(attrib=\"frictionloss\", values=np.array([5, 2, 2, 0.5, 1, 0.5, 0.5]))\n        self.set_joint_attribute(attrib=\"damping\", values=np.array([10, 5, 5, 1, 2, 1, 1]))\n")
P["noair"]=lambda:sub("assets/base.xml",'density="1.2" viscosity="0.00002"','density="0" viscosity="0"')   # no air drag
for ex in(0,1):
    for n,f in P.items():
        if not ex and n=="none": continue
        g("reset","--hard","pjl-base"); f(); ex and excl(); g("add","-A")
        open(f"{O}/{'excl' if ex else 'asis'}_{n}.diff","w").write(g("diff","--cached","pjl-base"))
g("reset","--hard","pjl-base")
