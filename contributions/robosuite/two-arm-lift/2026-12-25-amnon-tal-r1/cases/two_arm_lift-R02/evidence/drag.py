"""What else brakes joint 0: air drag, damping, dry friction (all left out of the page's equations).
python3 drag.py OUT.md RUN_AS_IS   (PYTHONPATH = the corrected export; "as is" is made here by disabling the exclusion)"""
import sys; sys.path.insert(0,"sim/tools/lib")
import numpy as np, mujoco, rlr_log as RL, robosuite as suite
out=open(sys.argv[1],"w"); w=lambda s="":(print(s),out.write(s+"\n"))
e=suite.make("TwoArmLift",robots=["Sawyer"]*2,env_configuration="opposed",has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False,seed=0); e.reset()
m=e.sim.model._model; q0=e.sim.data._data.qpos.copy(); j=m.joint("robot0_right_j0"); a=int(j.dofadr[0]); qa=int(j.qposadr[0])
air=(m.opt.density,m.opt.viscosity); damp=m.dof_damping.copy(); I0=m.body_inertia.copy(); ex=m.nexclude
pair={m.geom("robot0_link0_collision").id,m.geom("robot0_base_col").id}
fing=[b for b in range(m.nbody) if m.body(b).name.startswith("gripper0") and "finger" in m.body(b).name]
sig=[int(x) for x in m.exclude_signature]; l0=m.body("robot0_right_l0").id; bl=m.body("robot0_right_arm_base_link").id
k=[i for i,s in enumerate(sig) if s in ((bl<<16)+l0,(l0<<16)+bl)]; assert len(k)==1,(sig,bl,l0)
def test(asis,noair):
    m.opt.gravity[:]=0; m.dof_damping[:]=1e5; m.dof_damping[a]=damp[a]; m.opt.density,m.opt.viscosity=(0,0) if noair else air
    m.exclude_signature[k[0]]=0 if asis else sig[k[0]]
    d=mujoco.MjData(m); d.qpos[:]=q0; d.qpos[qa]=-3; T=[]; R=[]
    while d.time<8 and d.qpos[qa]<3:
        d.qfrc_applied[:]=0; d.qfrc_applied[a]=80; mujoco.mj_step(m,d); T.append((d.qvel[a],any({int(c.geom1),int(c.geom2)}==pair for c in d.contact[:d.ncon])))
        if len(T) in (21,101,201,401,901): mujoco.mj_forward(m,d); R.append((d.time,d.qvel[a],d.qfrc_fluid[a],d.qfrc_damper[a],d.qacc[a]))
    T=np.array(T); return T,R
w("80 N m on joint 0 of robot 0, all other joints held, no gravity, this scene (as in torque.py)\n")
w("| version | air | touch fraction p | highest speed, rad/s | mean speed, 2nd half, rad/s | eq. (7) with this p, rad/s | eq. (7) with drag c w^2, rad/s |\n|---|---|---|---|---|---|---|")
S={}
for asis in(1,0):
    for na in(0,1): S[asis,na]=test(asis,na)
d=mujoco.MjData(m); d.qpos[:]=q0; mujoco.mj_forward(m,d); mujoco.mj_mulM(m,d,(v:=np.zeros(m.nv)),np.eye(m.nv)[a]); I=v[a]
_,om,fl,_,_=S[0,0][1][-1]; c=-fl/om**2; b=2/(.95*.02)
for (asis,na),(T,R) in S.items():
    p=T[:,1].mean(); h=T[len(T)//2:,0].mean(); x=(1-p)*80/(p*b*I) if p else np.nan
    y=(-p*b*I+np.sqrt((p*b*I)**2+4*(1-p)**2*c*80))/(2*(1-p)*c) if not na else np.nan
    w(f"| {'as is' if asis else 'corrected'} | {'none' if na else 'as in the model'} | {p:.4f} | {T[:,0].max():.3f} | {h:.3f} | {x:.3f} | {y:.3f} |")
w(f"\nI = {I:.3f} kg m^2, b = {b:.1f} 1/s, c = {c:.2f} N m s^2/rad^2 (from the last line of the next table), joint damping {damp[a]:.2g} N m s/rad, dry friction {m.dof_frictionloss[a]:.2g} N m\n")
w("Corrected, with air: torques on joint 0 that oppose the 80 N m\n\n| time, s | speed, rad/s | air drag, N m | drag/speed^2 | damping, N m | dry friction, N m | acceleration, rad/s^2 |\n|---|---|---|---|---|---|---|")
for t,o,f,dd,ac in S[0,0][1]: w(f"| {t:.3f} | {o:.3f} | {-f:.2f} | {-f/o**2:.2f} | {-dd:.3f} | {m.dof_frictionloss[a]:.2g} | {ac:.4f} |")
# share of each body: drag with that body's box made negligible (inertia 1e-9), all others unchanged
m.opt.density,m.opt.viscosity=air
def fluid(bs):
    m.body_inertia[:]=I0; m.body_inertia[bs]=1e-9
    d=mujoco.MjData(m); d.qpos[:]=q0; d.qvel[a]=om; mujoco.mj_forward(m,d); m.body_inertia[:]=I0; return -d.qfrc_fluid[a]
A=fluid([]); rob=[b for b in range(m.nbody) if m.body(b).name.startswith(("robot0","gripper0")) and m.body_mass[b]>0]
w(f"\nAir drag at {om:.2f} rad/s: {A:.1f} N m; without robot 0's four finger bodies {fluid(fing):.1f} N m; also without its three nearly massless links (mass 1e-8 kg) {fluid(fing+[b for b in rob if m.body_mass[b]<1e-7]):.2f} N m\n")
w("Box that MuJoCo's air drag uses for a body (from its mass and inertia), and the drag torque that disappears without it\n\n| body | mass, kg | inertia, kg m^2 | box sides, m | its share of the drag, N m |\n|---|---|---|---|---|")
for q in rob:
    M,J=m.body_mass[q],I0[q]; w(f"| {m.body(q).name} | {M:.3g} | {', '.join(f'{x:.3g}' for x in J)} | {', '.join(f'{x:.2f}' for x in np.sqrt(np.maximum(6*np.array([J[1]+J[2]-J[0],J[0]+J[2]-J[1],J[0]+J[1]-J[2]])/M,0)))} | {A-fluid([q]):.2f} |")
# the reach itself, from the log
L=RL.Log(sys.argv[2]); M=L.model(); a=int(M.joint("robot0_right_j0").dofadr[0]); D=mujoco.MjData(M)
w("\nThe reach of the lift, as is, robot 0 (state from the log, every joint moving)\n\n| time, s | speed of joint 0, rad/s | air drag, N m | damping, N m | dry friction limit, N m |\n|---|---|---|---|---|")
n=1200; X=[]
for i in range(0,n): 
    D.qpos[:]=L.qpos[i]; D.qvel[:]=L.qvel[i]; mujoco.mj_fwdPosition(M,D); mujoco.mj_fwdVelocity(M,D); X.append((D.qvel[a],D.qfrc_fluid[a],D.qfrc_damper[a]))
X=np.array(X)
for i in sorted({480,int(np.argmax(abs(X[:,0]))),int(np.argmax(abs(X[:,1])))}): w(f"| {L.time[i]:.3f} | {X[i,0]:.3f} | {X[i,1]:.2f} | {X[i,2]:.3f} | {M.dof_frictionloss[a]:.2g} |")
w(f"\nLargest air drag on joint 0 before 2.4 s: {abs(X[:,1]).max():.2f} N m; median {np.median(abs(X[:,1])):.2f} N m")
