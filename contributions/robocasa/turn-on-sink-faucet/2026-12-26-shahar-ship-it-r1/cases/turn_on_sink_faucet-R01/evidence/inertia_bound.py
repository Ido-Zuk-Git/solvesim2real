"""inertia_bound.py OUT.json LEVER.json: inertia of a real lever: the model's own shape at steel density, and a deliberately heavy
uniform rod (0.5 kg, 0.15 m), J = M L^2 / 3; the torque and the force it takes to open a lever in time T with J, friction, damping."""
import sys, json
runs = json.load(open(sys.argv[2])); r = {"steel_over_water": 7.8}
r["own_inertia_kgm2"] = {k.split("/")[-1]: v["own_inertia"] for k, v in runs.items()}
r["own_inertia_steel_kgm2"] = {k: 7.8 * v for k, v in r["own_inertia_kgm2"].items()}
r["heavy_rod_kgm2"] = 0.5 * 0.15 ** 2 / 3; r["armature_over_heavy_rod"] = 2 / r["heavy_rod_kgm2"]
th = 0.40
r["torque_needed_Nm"] = {n: {T: tf + d * th / T + 2 * J * th / T ** 2 for T in (0.5, 1.0, 1.5, 2.0)} for n, J, tf, d in (("as_is", 2.0, 1.0, 0.5), ("corrected", 0.00055, 0.3, 0.05))}
r["m_eq_kg_at_r"] = {rr: 2 / rr ** 2 for rr in (0.0251, 0.0412, 0.0475, 0.0755, 0.0962)}
json.dump(r, open(sys.argv[1], "w"), indent=1); print(json.dumps(r, indent=1))
