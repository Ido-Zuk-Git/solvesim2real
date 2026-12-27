"""measure.py AS_IS CORRECTED OUT.json: seed's key numbers and time series from the two state logs."""
import sys,json;sys.path.insert(0,"sim/tools/lib")
import rlr_log,numpy as np
o={}
for nm,d in(("as_is",sys.argv[1]),("corrected",sys.argv[2])):
    L=rlr_log.Log(d);n=L.names;kb=n["key_bodies"];q=n["qpos"];r=json.load(open(d+"/run.json"))["scene_metrics"];t=L.time
    can=L.body_xpos[:,kb.index("Can_main")]*1e3;hand=L.body_xpos[:,[i for i,k in enumerate(kb) if "right_gripper" in k][0]]*1e3
    q1=L.qpos[:,q.index("gripper0_right_finger_joint1")]*1e3;q2=-L.qpos[:,q.index("gripper0_right_finger_joint2")]*1e3;w=q1+q2
    g=n["geom"];cg={i for i,x in enumerate(g) if x.startswith("Can_g")};N=[]
    for k in(1,2):
        p={i for i,x in enumerate(g) if x.startswith(f"gripper0_right_finger{k}")};a,b=L.contact_geom1,L.contact_geom2
        h=(np.isin(a,list(p))&np.isin(b,list(cg)))|(np.isin(a,list(cg))&np.isin(b,list(p)));N.append(np.bincount(L.contact_slot[h],L.contact_force[h,0],L.T))
    N=np.array(N);tc=r["t_close_s"];i0=int(np.argmin(abs(t-tc)));at=lambda s:int(np.argmin(abs(t-s)))
    two=np.nonzero((N.min(0)>5)&(t>tc))[0];zmin=hand[i0:at(tc+.5),2].min();up=np.nonzero((hand[:,2]>zmin+5)&(t>t[i0+int(hand[i0:at(tc+.5),2].argmin())]))[0][0]
    X=abs(w-w[i0]);tr=X[at(tc+1.0)];a_,b_=[int(np.argmax((X>f*tr)&(t>tc))) for f in(.2,.8)];v=(X[b_]-X[a_])/(t[b_]-t[a_])
    o[nm]=dict(seed=r["demo"],t_close=tc,t_release=r["t_release_s"],success=r["success"],start_of_motion_s=round(t[a_]-X[a_]/v-tc,3),travel_mm_s=round(v,1),
        both_pads_5N_after_s=round(t[two[0]]-tc,3) if len(two) else None,hand_up_5mm_after_s=round(t[up]-tc,3),hand_low_mm=round(zmin,1),
        hand_rise_when_both_pads_mm=round(hand[two[0],2]-zmin,1) if len(two) else None,can_lift_max_mm=round(can[:,2].max()-can[i0,2],1),can_z_rest=round(can[i0,2],1),
        peak_pad_force_N=[round(float(x),1) for x in N[:,i0:at(tc+1.5)].max(1)],bin_margin_mm=round(r["bin_margin_mm"],1),
        max_grip_offset_mm=round(float(np.nanmax(abs((q1-q2)/2)[at(tc+.8):at(r["t_release_s"])])),2),
        series=dict(t=[round(float(x),3) for x in t[i0-50:at(tc+1.4):10]-tc],w=[round(float(x),2) for x in w[i0-50:at(tc+1.4):10]],hand=[round(float(x),2) for x in hand[i0-50:at(tc+1.4):10,2]-zmin],can=[round(float(x),2) for x in can[i0-50:at(tc+1.4):10,2]-can[i0,2]],N=[round(float(x),2) for x in N.min(0)[i0-50:at(tc+1.4):10]]),
        table=[dict(dt=s,w=round(float(w[at(tc+s)]),1),hand=round(float(hand[at(tc+s),2]-zmin),1),can=round(float(can[at(tc+s),2]-can[i0,2]),1),N=[round(float(x),1) for x in N[:,at(tc+s)]]) for s in(0,.1,.2,.3,.4,.5,.6,.8,1.0)])
json.dump(o,open(sys.argv[3],"w"),indent=1)
for k,v in o.items():print(k,{a:b for a,b in v.items() if a not in("series","table")});[print("  ",x) for x in v["table"]]
