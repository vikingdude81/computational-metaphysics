"""NULL CALIBRATION [review obj 4, 6] — frozen before any registered seed is drawn.

For each stratum (observer class I, sample size n, known sigma): generate R i.i.d.
null replicates (plane environment; for D3 the world-invariant noise stream) and
compute the detection statistic s. tau_{I,n,sigma} := empirical 95th percentile.

These seeds live in a SEPARATE namespace (CAL_NS+) from selftest (0-9), pilot
(0-4) and the registered run (100-119) [obj 16]. The table written here is what
detection() must use; it may not be recomputed after registered data exist.

Writes results/calibration_tau.json. EXPLORATORY status: calibration is protocol
machinery, not a finding.
"""
import datetime
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env import observer_stream
from observers import detection

CAL_NS = 901000   # v2.2 recalibration namespace (v2.1 was >=900000, archived)
GRID = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
SIGMA = 2.0
NS = [100, 1000, 10000]
CLASSES = ["B", "C", "D1", "D2", "D3"]
REPS = {100: 2000, 1000: 2000, 10000: 5000}   # v2.2: R=5000 at n=10000 [PREREG v2.2 Part A]
HERE = os.path.dirname(os.path.abspath(__file__))


def null_stream(oclass, n, rep_idx):
    seed = CAL_NS + rep_idx
    # plane: channel is the identity -> the pure no-identification null
    return observer_stream("plane", 4.0, 4.0, SIGMA, n, oclass, seed)


def main():
    tau, summary = {}, []
    t0 = __import__("time").time()
    idx = 0
    for oclass in CLASSES:
        for n in NS:
            R = REPS[n]
            s_vals = []
            invalid = 0
            for r in range(R):
                st = null_stream(oclass, n, idx)
                idx += 1
                stats_list, status = detection(st, SIGMA, GRID, 0.10)  # tau arg unused; status recorded
                if status == "INVALID_FIT":
                    invalid += 1
                    s_vals.append(-np.inf)
                else:
                    # v2.1 statistic = max over axes (matches detection() rule)
                    s_vals.append(max(stats_list))
            arr = np.array(s_vals)
            fin = np.isfinite(arr)
            t95 = float(np.quantile(arr[fin], 0.95))
            fpr_at_tau = float(np.mean(arr[fin] >= t95))
            # QA1 split-half stability [PREREG v2.2 Part A]: tau from each half,
            # FPR of the other half must lie in [0.03, 0.07].
            h1, h2 = arr[fin][::2], arr[fin][1::2]
            ta, tb = np.quantile(h1, 0.95), np.quantile(h2, 0.95)
            qa1_a, qa1_b = float(np.mean(h2 >= ta)), float(np.mean(h1 >= tb))
            qa1_pass = (0.03 <= qa1_a <= 0.07) and (0.03 <= qa1_b <= 0.07)
            tau[f"{oclass}|{n}|{SIGMA}"] = t95
            summary.append(dict(cls=oclass, n=n, reps=R, invalid=invalid,
                                tau=t95, s_null_median=float(np.median(arr[fin])),
                                fpr_at_tau=fpr_at_tau,
                                fpr_incl_invalid=float(np.mean(arr >= t95)),
                                qa1_fpr_B_at_tauA=qa1_a, qa1_fpr_A_at_tauB=qa1_b,
                                qa1_pass=bool(qa1_pass)))
            print(f"{oclass:>3} n={n:<6} R={R:<5} invalid={invalid:<3} "
                  f"tau={t95:.4f}  med={np.median(arr[fin]):.4f}  "
                  f"QA1=({qa1_a:.3f},{qa1_b:.3f}) {'PASS' if qa1_pass else 'FAIL'}")
    out = dict(
        label="NULL-CALIBRATION-v2.2", generated=datetime.datetime.now().isoformat(timespec="seconds"),
        sigma=SIGMA, grid="exp-linspace(1,32,40)", seed_namespace=f">={CAL_NS}",
        rule="tau = empirical 95th percentile of null s (INVALID_FIT counted in "
             "denominator as non-detection); detection() compares s >= tau",
        tau=tau, summary=summary)
    path = os.path.join(HERE, "..", "results", "calibration_tau.json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(out, f, indent=1)
    print(f"\nwrote {path}  ({__import__('time').time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
