"""toy.py: one finger against a fixed object, drive force F, speed limit V, N passes per step, in the two solver orders of the PhysX manual.
Prints the mean contact force that results (N). Contact is an inelastic stop: it takes away the approach speed."""
def squeeze(m, F, V, last, N=32, dt=1/120, k=1e7, d=1e5):
    h = dt / N; v = 0.0; P = 0.0
    for _ in range(N * 50):
        contact = lambda v: (0.0, m * max(v, 0.0))
        a = v + F * h / m                       # drive at its force limit (its spring asks for far more)
        if last: v, p = contact(a); v = max(-V, min(V, v))
        else: a = max(-V, min(V, a)); v, p = contact(a)
        P += p
    return P / (N * 50 * h)
for m in (0.020, 0.027, 0.1, 1.0, 6.25):
    print(f"m {m:5.3f} kg: default order {squeeze(m, 100, .25, False):6.1f} N, contact last {squeeze(m, 100, .25, True):6.1f} N")
print("limit 50/150 N, 0.02 kg, default order:", round(squeeze(.02, 50, .25, False), 1), round(squeeze(.02, 150, .25, False), 1))
