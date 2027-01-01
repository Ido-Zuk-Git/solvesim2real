"""Fits torque = min(T, k (q0 - q)), >= 0, to the closing torque measured in S1 (the demo's table). usage: fit_spring.py"""
import numpy as np
from scipy.optimize import least_squares
q = np.array([0, 2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 22, 24, 26, 30.])
t = np.array([3.04, 3.428, 3.556, 3.656, 3.368, 3.032, 2.6, 1.972, 1.604, 1.352, .98, .716, .44, .2, 0])
f = lambda p, x: np.clip(p[1] * (p[2] - x), 0, p[0])
r = least_squares(lambda p: f(p, q) - t, [3.5, .2, 26])
T, k, q0 = r.x
print("T %.3f N m, k %.4f N m/deg = %.3f N m/rad, zero at %.2f deg, rms %.3f, max %.3f" % (T, k, k * 180 / np.pi, q0, np.sqrt(np.mean(r.fun**2)), abs(r.fun).max()))
for p in (r.x, (3.4, np.pi / 180 * 11.5, 25)):
    s = q0 - .56 / k if p is r.x else p[2] - .56 / p[1]
    print(np.round(p, 3), "rms %.3f max %.3f" % (np.sqrt(np.mean((f(p, q) - t)**2)), abs(f(p, q) - t).max()), "equals 0.56 N m friction at %.1f deg" % s, np.round(f(p, q), 2))
