"""apply_densities.py KITCHEN_OBJECTS.py: writes the density of densities.py into OBJ_CATEGORIES (used once to make the patch).
One number for every registry: a common property, before the first registry. A dict: inside each registry named."""
import ast, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from densities import D
p = Path(sys.argv[1]); src = p.read_text(); L = src.split("\n")
node = next(n for n in ast.parse(src).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "OBJ_CATEGORIES")
ins, seen = [], set()
for k in node.value.keywords:
    if k.arg not in D: continue
    seen.add(k.arg); d = D[k.arg][0]; reg = {x.arg: x for x in k.value.keywords if x.arg in ("objaverse", "aigen", "lightwheel")}
    first = min(reg.values(), key=lambda x: x.lineno)
    if not isinstance(d, dict): ins.append((first.lineno - 1, f"        density={d},")); continue
    for r, v in d.items():
        i = reg[r].lineno - 1
        if L[i].endswith("dict("): ins.append((i + 1, f"            density={v},")); continue
        head, args = L[i].rstrip("),").split("dict("); args = f"            {args},\n" if args else ""  # a registry on one line
        L[i] = f"{head}dict(\n{args}            density={v},\n        ),"
assert seen == set(D), set(D) - seen
for i, t in sorted(ins, reverse=True): L.insert(i, t)
p.write_text("\n".join(L)); compile(p.read_text(), str(p), "exec"); print(len(seen), "categories")
