"""link_assets.py SRC DST: give a RoboCasa clone DST the git-ignored files (assets, macros_private) of the read-only clone SRC, as
symlinks; writes nothing into SRC.  A directory that holds no tracked file is linked whole."""
import os, subprocess, sys
src, dst = map(os.path.abspath, sys.argv[1:3])
tracked = set(subprocess.run(["git", "-C", dst, "ls-files", "-z"], capture_output=True, text=True, check=True).stdout.split("\0"))
dirs = {d for t in tracked for d in [t[:i] for i, c in enumerate(t) if c == "/"]}
n, new = 0, []
def walk(rel):
    global n
    for e in os.scandir(os.path.join(src, rel)):
        r = os.path.join(rel, e.name) if rel else e.name
        if e.name in (".git", "__pycache__") or r in tracked: continue
        if e.is_dir(follow_symlinks=False) and r in dirs: walk(r); continue
        t = os.path.join(dst, r)
        if not os.path.lexists(t): os.symlink(os.path.join(src, r), t); n += 1
        new.append("/" + r)
walk("")
open(os.path.join(dst, ".git/info/exclude"), "w").write("\n".join(new) + "\n")
print(n, "links")
