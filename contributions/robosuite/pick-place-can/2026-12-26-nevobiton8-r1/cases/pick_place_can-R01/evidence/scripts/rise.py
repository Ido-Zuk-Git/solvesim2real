"""rise.py LOGDIR FLIPDIR... OUT.json: (1) pad height above the can from the log; (2) over all flip-tested demo seeds: how far the demonstrated hand has risen when the fingers would be shut
(after 0.26 s as is, 0.535 s with the measured hand) against the result."""
import sys,json,glob;sys.path.insert(0,"sim/tools/lib")
import rlr_log,numpy as np
L=rlr_log.Log(sys.argv[1]);g=L.names["geom"];kg=L.meta["arrays"]["geom_xpos"];r=json.load(open(sys.argv[1]+"/run.json"))["scene_metrics"];m=L.model()
i=int(np.argmin(abs(L.time-r["t_close_s"]-.1)));cols=L.names.get("key_geoms",g);p=[k for k,x in enumerate(cols) if x=="gripper0_right_finger1_pad_collision"][0]
pz=L.geom_xpos[i,p,2]*1e3;can=L.body_xpos[i,L.names["key_bodies"].index("Can_main"),2]*1e3;gid=g.index("gripper0_right_finger1_pad_collision");R=L.geom_xmat[i,p].reshape(3,3);hz=float((abs(R[2])*m.geom_size[gid]).sum()*1e3)
H=can+40-(pz-hz);print(f"pad centre {pz:.1f} mm, half height {hz:.1f} mm, can centre {can:.1f} mm, can top {can+40:.1f} mm: the hand may rise H = {H:.1f} mm before the pads' lower edge clears the top")
rows=[]
for d in sys.argv[2:-1]:
    for x in json.load(open(d+"/flips.json"))["results"]:
        if x["scene"]!="demo":continue
        z=np.load(f"cases/pick_place_can/demos/demo_{x['seed']:03d}.npz");c=int(np.argmax(z["action"][:,6]>0));h=z["hand_pos"][:,2]*1e3;lo=h[c:c+8].min();s=np.arange(len(h)-c)*.05
        rows.append(dict(seed=x["seed"],as_is=x["as_is"],fix=x["fix"],r26=round(float(np.interp(.26,s,h[c:])-lo),1),r54=round(float(np.interp(.535,s,h[c:])-lo),1)))
rows.sort(key=lambda a:a["r54"]);json.dump(dict(H=H,pad=pz,pad_half=hz,can=can,rows=rows),open(sys.argv[-1],"w"),indent=1)
print("seed rise@0.26 rise@0.535 corrected result");[print(a["seed"],a["r26"],a["r54"],"success" if a["fix"] else "FAILURE") for a in rows]
