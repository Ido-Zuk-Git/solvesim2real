"""fetch_layers.py LIST.json OUT_DIR   the USD layers (no textures) of RoboDojo's objects, by range requests into the .usdz files of the public dataset at the pinned revision."""
import io, json, os, sys, time, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor
BASE = "https://huggingface.co/datasets/RoboDojo-Benchmark/RoboDojo/resolve/7289160159f99f9a65d3dc56921b053e14676326/"
class Remote(io.RawIOBase):
    def __init__(s, url, size): s.u, s.n, s.p, s.b, s.o = url, size, 0, b"", 0
    def seekable(s): return True
    def readable(s): return True
    def tell(s): return s.p
    def seek(s, o, w=0): s.p = o if w == 0 else s.p + o if w == 1 else s.n + o; return s.p
    def read(s, k=-1):
        k = s.n - s.p if k < 0 else min(k, s.n - s.p)
        if k <= 0: return b""
        if not (s.o <= s.p and s.p + k <= s.o + len(s.b)):
            a, e = s.p, min(s.n, s.p + max(k, 1 << 18)) - 1
            for t in range(6):
                try: s.b = urllib.request.urlopen(urllib.request.Request(s.u, headers={"User-Agent": "curl", "Range": f"bytes={a}-{e}"}), timeout=60).read(); break
                except Exception:
                    if t == 5: raise
                    time.sleep(2 ** t)
            s.o = a
        r = s.b[s.p - s.o:s.p - s.o + k]; s.p += k; return r
def one(x):
    p, n = x; d = os.path.join(sys.argv[2], *p.split("/")[3:-1]); name = os.path.basename(p)
    try:
        r = Remote(BASE + p, n); os.makedirs(d, exist_ok=True)
        if not p.endswith(".usdz"): open(os.path.join(d, name), "wb").write(r.read()); return 1
        for i in zipfile.ZipFile(r).infolist():
            if i.filename.lower().endswith((".usd", ".usda", ".usdc")):
                t = os.path.normpath(os.path.join(d, name[:-5], i.filename)); assert t.startswith(os.path.normpath(d))
                if not os.path.exists(t): b = zipfile.ZipFile(r).read(i); os.makedirs(os.path.dirname(t), exist_ok=True); open(t, "wb").write(b)
        return 1
    except Exception as e: print("FAILED", p, repr(e)[:200]); return 0
L = json.load(open(sys.argv[1])); print(sum(ThreadPoolExecutor(12).map(one, L)), "of", len(L))
