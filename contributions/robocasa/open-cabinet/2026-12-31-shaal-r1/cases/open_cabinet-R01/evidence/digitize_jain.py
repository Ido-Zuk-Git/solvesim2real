"""Read the kitchen-cabinet opening force of Jain et al. 2010, Fig. 1 (vector plot, page 1) off a 500 dpi rendering.
usage: digitize_jain.py PAGE_CROP.png OUT.csv   (crop: pdftoppm -r 500 -f 1 -l 1 -x 2450 -y 2150 -W 650 -H 480)"""
import sys
import numpy as np
from PIL import Image
im = np.asarray(Image.open(sys.argv[1]).convert("RGB")).astype(int)
r, g, b = im[..., 0], im[..., 1], im[..., 2]
curve = (g > r + 15) & (g > b + 30)
# axis calibration, from the frame and the tick marks: 40 deg at x=427, 60 deg at x=595; 0 N at y=436, 10 N at y=128.5
x40, x60, y0, y10 = 427, 595, 436, 128.5
rows = []
for deg in range(1, 58):
    x = int(round(x40 + (deg - 40) * (x60 - x40) / 20))
    y = np.where(curve[:, x - 1:x + 2].any(axis=1))[0]
    f = (y0 - y) * 10 / (y0 - y10)
    rows.append((deg, f.min(), np.median(f), f.max()))
np.savetxt(sys.argv[2], rows, fmt="%.2f", delimiter=",", header="angle_deg,force_min_N,force_median_N,force_max_N", comments="")
