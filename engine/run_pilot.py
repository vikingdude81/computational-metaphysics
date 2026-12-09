"""EXPLORATORY PILOT — runs the pre-registered grid with 5 seeds.
Labelled EXPLORATORY: results here inform the design of the registered run (20 seeds,
hash-locked entrypoint) and may NOT be reported as findings for H1-H4.
Writes results/pilot_YYYY-MM-DD.json and a markdown summary to stdout.
"""
import datetime
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env import observer_stream
from observers import estimate_2d, estimate_1d, detection, axis_loglik

GRID = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
SEEDS = range(5)  # pilot only; registered = 20


def main():
    rows = []
    for L1 in (2.0, 4.0, 8.0):
        for sr in (0.25, 0.5, 1.0, 2.0):
            sigma = sr * L1
            for n in (100, 1000, 10000):
                recBx, recBy, detB, recCx, sD, errD = [], [], [], [], [], []
                for s in SEEDS:
                    b = observer_stream("torus", L1, L1, sigma, n, "B", s)
                    Lx, Ly, _, _ = estimate_2d(b, sigma, GRID)
                    recBx.append(abs(Lx - L1) / L1)
                    recBy.append(abs(Ly - L1) / L1)
                    _, det = detection(b, sigma, GRID)
                    detB.append(det)
                    c = observer_stream("torus", L1, L1, sigma, n, "C", s)
                    Lcx, _ = estimate_1d(c[:, 0], sigma, GRID)
                    recCx.append(abs(Lcx - L1) / L1)
                    d = observer_stream("torus", L1, L1, sigma, n, "D", s)
                    sD.append(detection(d, sigma, GRID)[0])
                    Ldx, _, _, _ = estimate_2d(d, sigma, GRID)
                    errD.append(abs(Ldx - L1) / L1)
                rows.append(dict(L1=L1, sigma_over_L=sr, n=n,
                                 B_err_x=float(np.median(recBx)),
                                 B_err_y=float(np.median(recBy)),
                                 B_detect_frac=float(np.mean(detB)),
                                 C_err_x=float(np.median(recCx)),
                                 D_err_x=float(np.median(errD)),
                                 D_s_median=float(np.median(sD))))
                r = rows[-1]
                print(f"L1={L1:<4} s/L={sr:<5} n={n:<6} Bx={r['B_err_x']:.3f} "
                      f"By={r['B_err_y']:.3f} detB={r['B_detect_frac']:.1f} "
                      f"Cx={r['C_err_x']:.3f} Dx={r['D_err_x']:.3f}")
    outdir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          "results")
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, f"pilot_{datetime.date.today().isoformat()}.json")
    with open(path, "w") as f:
        json.dump(dict(label="EXPLORATORY-PILOT", prereg="v1", seeds=5, rows=rows), f,
                  indent=1)
    print(f"\nwrote {path}")


if __name__ == "__main__":
    main()
