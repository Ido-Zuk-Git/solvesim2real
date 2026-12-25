"""Wipe with its default settings: after how many control steps does the episode end?  python3 wipe_done.py   (PYTHONPATH = an export)"""
import numpy as np, robosuite as suite
for R in("Sawyer","Panda"):
    n=[]
    for s in range(3):
        e=suite.make("Wipe",robots=R,has_renderer=False,has_offscreen_renderer=False,use_camera_obs=False,horizon=200,seed=s); e.reset(); k=0; done=False
        while not done: _,_,done,_=e.step(np.zeros(e.action_dim)); k+=1
        n.append(k)
    print(f"{R}: zero action, seeds 0-2, ends after {n} of 200 steps")
