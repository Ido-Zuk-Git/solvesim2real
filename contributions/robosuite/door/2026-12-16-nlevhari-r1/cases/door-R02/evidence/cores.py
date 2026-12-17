"""Construct admissible inertias at the original masses and centroids, in body axes.
Weights and sizes are illustrative choices inside the compiled geometry, not measurements.
"""
from pathlib import Path
import numpy as np
import sys, json

def cores():
    results = {}
    # Same central x second moment as the single 190 mm half-width block.
    # Leave a channel for the rotating spindle at the left end of the panel.
    shift = np.sqrt((.190**2 - .070**2)/3)
    for name, mass, center, points, half in [
        ("Door_door", 2.43455, [.0296816,-.00152345,0],
         [[.0296816+s*shift,-.00152345,0] for s in (-1,1)], [[.070,.018,.285]]*2),
        ("Door_latch", .1, [-.017762,.0138544,0],
         [[.085,-.1,0],[-.055,.05,0],[0,0,0]],
         [[.060,.014,.019],[.023,.011,.016],[.017,.060,.017]])]:
        points, half, center = map(np.array, (points, half, center))
        # Independent equations for mass and the two in-plane first moments.
        weights = np.linalg.solve(np.vstack([np.ones(3),points[:,:2].T]),
                                  np.r_[1., center[:2]]) if len(points)==3 else np.array([.5,.5])
        assert min(weights)>0 and np.allclose(weights @ points, center, atol=1e-15)
        # Integral of s^2 over [-h,h] divided by 2h is h^2/3. Add centroid shifts.
        offsets = points-center
        cov = np.diag(weights @ (half**2/3)) + (offsets.T * weights) @ offsets
        I = mass * (np.trace(cov)*np.eye(3)-cov)
        full = I[[0,1,2,0,0,1],[0,1,2,1,2,2]]
        results[name] = dict(mass_kg=mass, centroid_m=center.tolist(), centers_m=points.tolist(),
                             half_m=half.tolist(), fractions=weights.tolist(), inertia_kg_m2=I.tolist(),
                             xml=' '.join(f'{v:.15g}' for v in full))
    return results

if __name__ == '__main__':
    Path(sys.argv[1]).write_text(json.dumps(cores(),indent=2)+'\n')
