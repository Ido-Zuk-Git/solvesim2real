import subprocess,sys,os
C=sys.argv[1]; D=C+'/runs/sim'; F=D+'/robosuite/controllers/parts/arm/osc.py'
git=lambda *a:subprocess.run(['git','-C',D,*a],check=True,capture_output=True,text=True).stdout
def mk(name,expr,kp=1.0):
    git('reset','--hard','pjl-base'); s=open(F).read()
    a="        # Compute nullspace matrix (I - Jbar * J) and lambda matrices ((J * M^-1 * J^T)^-1)\n"; assert s.count(a)==1
    s=s.replace(a,f"        armature = np.diag(self.sim.model.dof_armature[self.qvel_index])\n        mass_matrix = {expr}\n\n"+a)
    i=s.index(a); h,t=s[:i],s[i:]; assert t.count('self.mass_matrix')==2
    s=h+t.replace('self.mass_matrix','mass_matrix')
    if kp!=1:
        for o,n in [("np.array(self.kp[0:3])",f"{kp} * np.array(self.kp[0:3])"),("np.array(self.kp[3:6])",f"{kp} * np.array(self.kp[3:6])"),("vel_pos_error, self.kd[0:3]",f"vel_pos_error, {kp**.5} * self.kd[0:3]"),("vel_ori_error, self.kd[3:6]",f"vel_ori_error, {kp**.5} * self.kd[3:6]")]:
            assert s.count(o)==1,o; s=s.replace(o,n)
    open(F,'w').write(s); git('add','-A'); open(f'{C}/runs/diffs/{name}.diff','w').write(git('diff','--cached','pjl-base')); git('reset','--hard','pjl-base')
mk('full_kp041',"self.mass_matrix",0.41)   # 993/2424: same median stiffness as links only, current model
mk('full_kp036',"self.mass_matrix",0.36)   # 279/772: same as links only, PR 878 model
mk('full_kp068',"self.mass_matrix",0.68)   # 524/772: same as links + residual, PR 878 model
