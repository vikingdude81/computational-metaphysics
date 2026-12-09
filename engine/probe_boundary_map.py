"""Machinery-QA probe (namespace 800000+, NOT registered seeds): map B-class
recovery error and PER-AXIS detection statistic vs calibrated tau across the
frozen L grid. Purpose: establish the DIRECTION of the identifiability
boundary before PREREG v2.1 freezes expected-fail probes.

v2.1 note: v2's summed statistic conflated the two axes (y stays L2=5.0 and is
always strongly wrapped here), making every cell look detected. This probe
reports the x axis (L1 varies) and y axis (L2=5.0 fixed) separately.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env import observer_stream
from observers import estimate_1d, axis_stat

GRID = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
tab = json.load(open(os.path.join(os.path.dirname(__file__), "..", "results", "calibration_tau.json")))
tau = {n: tab["tau"][f"B|{n}|2.0"] for n in (1000, 10000)}

print(f"{'L1':>4} {'s/L':>6} |"
      f" {'ex_err':>7} {'sx_med':>7} {'detx':>5} | {'ey_err':>7} {'sy_med':>7} {'dety':>5} |"
      f" {'ex10k':>7} {'sx10k':>7} {'dx10k':>5} {'sy10k':>7} || tau {tau[1000]:.4f}/{tau[10000]:.5f}")
for L1 in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32):
    row = f"{L1:>4} {2.0/L1:>6.3f} |"
    acc = {}
    for n in (1000, 10000):
        for s in range(800000, 800010):
            st = observer_stream("torus", float(L1), 5.0, 2.0, n, "B", s)
            for axis, Ltrue, key in ((0, L1, "x"), (1, 5.0, "y")):
                Lh, _ = estimate_1d(st[:, axis], 2.0, GRID)
                sv = axis_stat(st[:, axis], 2.0, GRID)
                k = f"{key}{'' if n == 1000 else '10k'}"
                acc.setdefault(k + "_err", []).append(abs(Lh - Ltrue) / Ltrue if Lh is not None else 1.0)
                acc.setdefault(k + "_s", []).append(sv if sv is not None else -np.inf)
                acc.setdefault(k + "_det", []).append((sv or -9) >= tau[n])
    row += (f" {np.median(acc['x_err']):>7.4f} {np.median(acc['x_s']):>7.4f} {sum(acc['x_det']):>3}/10 |"
            f" {np.median(acc['y_err']):>7.4f} {np.median(acc['y_s']):>7.4f} {sum(acc['y_det']):>3}/10 |"
            f" {np.median(acc['x10k_err']):>7.4f} {np.median(acc['x10k_s']):>7.4f} {sum(acc['x10k_det']):>3}/10"
            f" {np.median(acc['y10k_s']):>7.4f} ||")
    print(row)
