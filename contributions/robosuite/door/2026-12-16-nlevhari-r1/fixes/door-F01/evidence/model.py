"""Derive independent one-factor patches and the final Panda MJCF from manufacturer fields."""
import json, difflib, re, subprocess, sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[1]/'runs/upstream'
src = here.parent/'runs/sources'
pin = '5ce6643f3092639d08f7b0f90ed1c6a84f50552c'
files=['robosuite/models/assets/robots/panda/robot.xml','robosuite/models/assets/grippers/panda_gripper.xml']
def fields(name):
    records={}
    for line in (src/name).read_text().splitlines():
        if not line.strip() or line.startswith('#'): continue
        key,val=map(str.strip,line.split(':',1))
        if not line[0].isspace():
            records[key]=r={}
        elif val: r[key]=val
    return records

arm,hand,limits=map(fields,['arm','hand','limits'])
def inertial(d,rotate=0):
    assert d['rpy']=='0 0 0'
    x,y,z=d['xyz'].split()
    xx,yy,zz,xy,xz,yz=[d[k] for k in 'xx yy zz xy xz yz'.split()]
    if rotate==90:
        x,y,xx,yy,xz,yz=str(-float(y)),x,yy,xx,str(-float(yz)),'0'
    if rotate==180:
        y,yz=str(-float(y)),str(-float(yz))
    return f'<inertial pos="{x} {y} {z}" mass="{d["mass"]}" fullinertia="{xx} {yy} {zz} {xy} {xz} {yz}"/>'

parts=['shoulder','joint5','tip','finger','palm','flange','wrist','proximal','base']
def apply(s,enabled):
    for i in range(1,6):
        if ('joint5' if i==5 else 'shoulder') in enabled:
            e=limits[f'joint{i}']['effort']
            s=s.replace(f'ctrlrange="-80.0 80.0" joint="joint{i}"',f'ctrlrange="-{e} {e}" joint="joint{i}"')
    lines=[]
    for line in s.splitlines(keepends=True):
        b=re.search('<body name="([^"]*)"',line)
        if b: body=b[1]
        if '<inertial ' in line:
            indent=line[:line.index('<')]
            if body=='right_hand' and 'flange' in enabled:
                line=indent+'<!-- The tool frame has no payload of its own. -->\n'
            if body.startswith('link') and (body in enabled or {'link7':'wrist','link0':'base'}.get(body,'proximal') in enabled):
                line=indent+inertial(arm[body])+'\n'
                if body=="link1":
                    line=indent+"<!-- Gaz et al. (doi:10.1109/LRA.2019.2931248) link dynamics fitted inside the collision hulls. -->\n"+line
                if body=='link0':
                    line=indent+'<!-- Masses from franka_description robots/fr3 (7aeeddc4), as advised in issue 23. -->\n'+line
            if body=='right_gripper' and 'palm' in enabled:
                line=indent+'<!-- franka_description, end_effectors/franka_hand/inertials.yaml (7aeeddc4). Rotate with hand mesh (+90 deg). -->\n'+indent+inertial(hand['hand'],90)+'\n'
            if body.endswith('finger') and 'finger' in enabled:
                line=indent+inertial(hand['leftfinger'],180 if body=='rightfinger' else 0)+'\n'
                if body=='leftfinger':
                    line=indent+'<!-- Finger inertias include the fixed pads. The right mesh is rotated 180 deg about z. -->\n'+line
            if body.endswith('_tip') and 'tip' in enabled:
                line=indent+'<inertial pos="0 0 0" mass="0" diaginertia="0 0 0"/>\n'
        lines.append(line)
    return ''.join(lines)
if __name__=='__main__':
    arm.update(json.loads((here/'fit.json').read_text()))
    original={f:subprocess.check_output(['git','-C',root,'show',pin+':'+f],text=True) for f in files}
    for case in parts+['bodies','model']:
        only={'bodies':parts[2:],'model':parts}.get(case,[case])
        patch=''
        for f,s in original.items():
            new=apply(s,only)
            if case=='model' and '--write' in sys.argv:
                (root/f).write_text(new)
            patch+=''.join(difflib.unified_diff(s.splitlines(True),new.splitlines(True),'a/'+f,'b/'+f))
        assert patch
        (here/(case+'.diff')).write_text(patch)
