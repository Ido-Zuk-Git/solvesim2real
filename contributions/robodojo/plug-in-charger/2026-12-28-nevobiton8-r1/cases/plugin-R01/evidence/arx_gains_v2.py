"""Reads, without running it, the arm gains in ARX's current X5 library V2.1.5 (bimanual/__init__...so, BSD-3 licence).
Usage: arx_gains_v2.py LIBRARY OUT.txt   (needs objdump and readelf)
The library is a compiled Python module with its symbols.  The module body of bimanual.hardware.controller builds
KP_ARM = np.array([...]) and KD_ARM = np.array([...]); every name and number it loads is printed in program order."""
import hashlib
import re
import struct
import subprocess
import sys

lib, dst = sys.argv[1:]
b = open(lib, "rb").read()
BASE, SIZE = 0x2B0DE0, 6896  # the module's table of constants (readelf -s: __pyx_mstate_global_static of controller.c)
sh = lambda *a: subprocess.run(a, capture_output=True, text=True, check=True).stdout.splitlines()
dis = lambda a, z: sh("objdump", "-d", "--no-show-raw-insn", f"--start-address={a}", f"--stop-address={z}", lib)
names, cur, nm, tag = {}, False, None, ""
for l in sh("readelf", "--debug-dump=info", lib):
    m = re.search(r"Abbrev Number: \d+ \((DW_TAG_\w+)\)", l)
    if m:
        tag, nm = m.group(1), None
        cur = cur and tag != "DW_TAG_structure_type"
    elif tag == "DW_TAG_structure_type" and "DW_AT_byte_size" in l:
        cur = l.split(":")[-1].strip() == str(SIZE)
    elif cur and tag == "DW_TAG_member" and "DW_AT_name" in l:
        nm = l.split(": ")[-1].strip()
    elif cur and tag == "DW_TAG_member" and "DW_AT_data_member_location" in l and nm:
        names[int(l.split(":")[-1].strip(), 0)] = nm
num, last = {}, None
for l in dis("0x56c30", "0x56f64"):  # __Pyx_InitConstants of controller.c
    m = re.search(r"movsd\s.*# ([0-9a-f]+)", l)
    last = struct.unpack_from("<d", b, int(m.group(1), 16))[0] if m else 0.0 if "xorps" in l else last
    m = re.search(r"mov\s+%rax,.*# ([0-9a-f]+)", l)
    if m and last is not None:
        num[int(m.group(1), 16) - BASE], last = last, None
seq = []
for l in dis("0x57289", "0x5ff95"):  # __pyx_pymod_exec_controller
    m = re.search(r"# ([0-9a-f]+) <__pyx_mstate", l)
    if m:
        o = int(m.group(1), 16) - BASE
        seq.append(num.get(o, names.get(o, hex(o))))
out = [f"sha256 {hashlib.sha256(b).hexdigest()}"]
for k, u in (("KP_ARM", "N m/rad"), ("KD_ARM", "N m s/rad")):
    i = seq.index(f"__pyx_n_s_{k}")
    out.append(f"{k}, joints 1-6: {[x for x in seq[i - 8:i] if isinstance(x, float)][-6:]} {u}")
open(dst, "w").write("\n".join(out) + "\n")
print("\n".join(out))
