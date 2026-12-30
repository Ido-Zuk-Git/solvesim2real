"""load_share.py RUN...   share of the episode's physics steps with: a nut in a gripper; a nut touching a bolt; both on the same nut; bolt contact force by quantile; nut at rest"""
import json, sys, numpy as np
for d in sys.argv[1:]:
    D = json.load(open(d + "/log/description.json")); Z = np.load(d + "/log/state.npz"); P = D["arrays"]["nut_contact"]["axis2"]; i_b = [i for i, p in enumerate(P) if "bolt" in p]; i_f = [i for i, p in enumerate(P) if "finger" in p or "hand" in p or "link" in p]
    C = Z["nut_contact"]; F = np.abs(C[..., 3]) if C.shape[-1] > 3 else C; n = F.shape[1]; b = F[:, :, i_b].sum(2); f = F[:, :, i_f].sum(2)
    mv = np.stack([np.r_[0, np.linalg.norm(np.diff(Z[f"nut{k}_pose"][:, :3], axis=0), axis=1)] / 0.004 for k in range(3)], 1)
    print(d.split("/")[-1], C.shape, P[:3], "held %.2f on bolt %.2f both %.2f both&bolt>20N %.2f >80N %.2f | some nut moving>1mm/s %.2f" % ((f > 0).any(1).mean(), (b > 0).any(1).mean(), ((f > 0) & (b > 0)).any(1).mean(), ((f > 0) & (b > 20)).any(1).mean(), ((f > 0) & (b > 80)).any(1).mean(), (mv > 1e-3).any(1).mean()))
