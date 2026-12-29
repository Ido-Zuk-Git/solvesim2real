"""link_assets.py SUITE_TREE EXPORT: link the downloaded assets an export has and a plain RoboCasa checkout lacks, so that upstream's tests can load kitchens."""
import sys
from pathlib import Path
dst, src = (Path(p).resolve() / "robocasa/models/assets" for p in sys.argv[1:3])
def merge(a, z):
    for x in sorted(a.iterdir()):
        y = z / x.name
        if not y.exists(): y.symlink_to(x.resolve() if x.is_symlink() else x)
        elif x.is_dir() and y.is_dir() and not y.is_symlink(): merge(x, y)
merge(src, dst); print("linked", dst)
