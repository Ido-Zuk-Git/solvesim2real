"""thr.py DIR: which mass or density on geoms that MuJoCo leaves out (inertiagrouprange) survives a save and still loads. DIR: for the temporary file."""
import sys
import mujoco, tempfile, os
T='<mujoco><compiler inertiagrouprange="0 0"/><worldbody><body name="a"><freejoint/><geom type="box" size=".1 .2 .03" group="1" contype="0" conaffinity="0" {a}/><geom type="box" size=".1 .1 .005" group="1" contype="0" conaffinity="0" {a}/><body><geom size=".05" density="1900"/></body></body></worldbody></mujoco>'
for a in ['mass="0"','density="0"']+[f'mass="{x}"' for x in ('1e-12','1e-9','1e-8','1e-7','1e-6','1e-5','1e-4')]+[f'density="{x}"' for x in ('1e-9','1e-6','1e-4','1e-3')]:
    m=mujoco.MjModel.from_xml_string(T.format(a=a)); f=tempfile.mktemp(dir=sys.argv[1]); mujoco.mj_saveLastXML(f,m); s=open(f).read(); os.remove(f)
    g=s.split('<geom')[1].split('/>')[0]
    try: r=mujoco.MjModel.from_xml_string(s).body_mass
    except Exception as e: r=str(e)[:70]
    print(a,'| saved:',[w for w in g.split() if w[:4] in('mass','dens')],'|',r)
