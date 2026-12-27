"""survey_table.py OUTDIR : markdown table of survey.sh's runs, without | with the fix"""
import glob, json, os, statistics as st, sys
R = {}
for f in glob.glob(sys.argv[1] + "/*/*/*/run.json"):
    n, s, side = f.split("/")[-4:-1]; R.setdefault(n, {}).setdefault(side, {})[int(s)] = json.load(open(f))
print("| run | hand | runs | identical | largest jaw mismatch, mm or mrad | success | lifted, mm (median) | cube shift while closing, mm (median) | solver warnings | finite |\n|---|---|---|---|---|---|---|---|---|---|")
for n, d in sorted(R.items()):
    a, b = d.get("without", {}), d.get("with", {}); k = sorted(set(a) & set(b)); g = lambda f: f"{f(a)} \\| {f(b)}"
    med = lambda key: g(lambda x: round(st.median(x[i][key] for i in k), 1)) if key in a[k[0]] else ""
    print(f"| {n} | {'+'.join(sorted(set(a[k[0]]['grippers'])))} | {len(k)} | {sum(a[i]['hash'] == b[i]['hash'] for i in k)} | {g(lambda x: round(max(x[i]['max_jaw_mismatch'] for i in k) * 1e3, 3))} | "
          f"{g(lambda x: sum(x[i]['success'] for i in k))} | {med('lifted_mm')} | {med('cube_shift_mm')} | {g(lambda x: sum(x[i]['warnings'] for i in k))} | {g(lambda x: all(x[i]['finite'] for i in k))} |")
