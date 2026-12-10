"""PREREG v3 PART A — calibration fit (ns 980000-989999) + independent
validation (ns 990000-999999). Frozen artifact: results/calibration_tau_v3.json

Blocker fixes implemented (round-2 review Part V):
 - registry reservation before drawing (one-shot), O_EXCL artifact;
 - conditional vs unconditional FPR handled explicitly: τ_x conditional on
   valid fit + separate invalid-rate gate; τ_Λ and τ_S unconditional
   (invalid => -inf counted as non-detection);
 - full schema on artifact + SHA-256 printed and recorded.
"""
import datetime
import json
import os
import sys
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env import observer_stream
from observers import axis_stat, axis_loglik, unwrapped_loglik
from v3_common import (SIGMA, GRID_NAME, L_of, wilson_ci, reserve,
                       mark_consumed, write_new)
import statistics as _st

FIT_NS, VAL_NS = 1060000, 1080000  # attempt 5 FINAL (amendment 5; attempts 1-4 consumed)
REPS_FIT = {1000: 10000, 10000: 6000}   # amendment 4 pool sizes retained
VAL_R = {1000: 10000, 10000: 8000}      # amendment 4 pool sizes retained
ATTEMPT = 5
QA = bool(os.environ.get("V3_QA_MODE"))   # QA: ns 800000+, no registry, scratch artifact
if QA:
    FIT_NS, VAL_NS = 800000, 810000
    REPS_FIT = {1000: 400, 10000: 300}
    VAL_R = {1000: 300, 10000: 300}
GRID = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
assert GRID_NAME == "exp-linspace(1,32,40)"
CELLS = [(E, n) for E in (1, 3, 5, 10) for n in (1000, 10000)]
LR_L = {n: sorted(L_of(E, n) for (E, nn) in CELLS if nn == n) for n in (1000, 10000)}
HERE = os.path.dirname(os.path.abspath(__file__))


def null_x(n, seed):
    # plane class-B: x column is the pure iid N(0, sigma) null stream
    return observer_stream("plane", 4.0, 4.0, SIGMA, n, "B", seed)[:, 0]


def stats_of(x):
    """Return dict of statistic values (None = invalid for that statistic)."""
    out = {"x": axis_stat(x, SIGMA, GRID)}
    u = unwrapped_loglik(x, SIGMA)
    n = len(x)
    for L in LR_L[n]:
        la = axis_loglik(x, L, SIGMA)
        out[f"LR@{L:.6f}"] = (la - u) / n if np.isfinite(la) else None
    out["S"] = 2.0 * float(np.max(np.abs(x)))
    return out


def pool(ns, counts, label):
    """Yield (n, stats) over pooled seeds; each seed stream feeds ALL statistics."""
    idx = 0
    rows = []
    t0 = time.time()
    for n in (1000, 10000):
        for r in range(counts[n]):
            rows.append((n, stats_of(null_x(n, ns + idx))))
            idx += 1
        print(f"[{label}] n={n} done ({time.time()-t0:.0f}s)", flush=True)
    return rows


def cond_q95(rows, n, key):
    vals = [s[key] for (nn, s) in rows if nn == n and s[key] is not None]
    inv = sum(1 for (nn, s) in rows if nn == n and s[key] is None)
    if not vals:
        return None, 0, inv
    return float(np.quantile(vals, 0.95)), len(vals), inv


def main():
    if not QA:
        mark_consumed("calib-v3-fit")           # attempt-1 (amendment 2)
        mark_consumed("calib-v3-fit-attempt2")  # attempt-2 (amendment 3)
        mark_consumed("calib-v3-fit-attempt3")  # attempt-3 (amendment 4)
        mark_consumed("calib-v3-validation")    # attempt-3 val pool
        mark_consumed("calib-v3-fit-attempt4")  # attempt-4 (amendment 5)
        mark_consumed("calib-v3-validation-attempt4")
        reserve(f"calib-v3-fit-attempt{ATTEMPT}", FIT_NS, FIT_NS + sum(REPS_FIT.values()) - 1)
    fit = pool(FIT_NS, REPS_FIT, "fit")

    tau, strat = {}, []
    for n in (1000, 10000):
        t, k, inv = cond_q95(fit, n, "x")
        assert inv / (k + inv) <= 0.01, f"MLE-arm null invalid rate gate FAIL n={n}"
        tau[f"x|{n}"] = t
        strat.append(dict(key=f"x|{n}", n=n, reps=k, invalid=inv, tau=t,
                          rule="conditional-95th-pct"))
        tS, kS, _ = cond_q95(fit, n, "S")
        tau[f"S|{n}"] = tS
        strat.append(dict(key=f"S|{n}", n=n, reps=kS, invalid=0, tau=tS,
                          rule="unconditional-95th-pct"))
        for L in LR_L[n]:
            tL, kL, invL = cond_q95(fit, n, f"LR@{L:.6f}")
            if kL >= 100:
                tau[f"LR|{n}|{L:.6f}"] = tL
                strat.append(dict(key=f"LR|{n}|{L:.6f}", n=n, L=L, reps=kL,
                                  invalid=invL, tau=tL,
                                  rule="conditional-95th-pct; decision=lam>=tau, invalid=>non-detect"))
            else:
                # amendment 2: LR arm infeasible at this dosage; structural size e^-E
                strat.append(dict(key=f"LR|{n}|{L:.6f}", n=n, L=L, reps=kL,
                                  invalid=invL, tau=None,
                                  rule="NA_CELL (valid nulls <100); structural "
                                       "P(null stream inside domain)="
                                       f"{(1 - _st.NormalDist().cdf(-L/2/SIGMA)*2)**n:.3e}"))

    # QA1 split-half on x arm (DIAGNOSTIC ONLY per PREREG v3)
    qa1 = {}
    for n in (1000, 10000):
        vals = np.array([s["x"] for (nn, s) in fit if nn == n and s["x"] is not None])
        h1, h2 = vals[::2], vals[1::2]
        qa1[n] = (float(np.mean(h2 >= np.quantile(h1, 0.95))),
                  float(np.mean(h1 >= np.quantile(h2, 0.95))))

    out = dict(label="NULL-CALIBRATION-v3" + ("-QA" if QA else ""),
               generated=datetime.datetime.now().isoformat(timespec="seconds"),
               sigma=SIGMA, grid=GRID_NAME,
               fit_namespace=f"{FIT_NS}-{FIT_NS+sum(REPS_FIT.values())-1}",
               prereg="docs/PREREG_v3.md @ de5b6e9 + amendment",
               tau=tau, strata=strat,
               qa1_x_fpr_diag=qa1,
               validation=dict(namespace=f"{VAL_NS}-{VAL_NS+sum(VAL_R.values())-1}",
                               status="PENDING"))
    path = os.path.join(HERE, "..", "results",
                        "calibration_tau_v3_QA.json" if QA else
                        f"calibration_tau_v3_attempt{ATTEMPT}.json")
    write_new(path, out)
    if not QA:
        mark_consumed(f"calib-v3-fit-attempt{ATTEMPT}")

    # ---- Stage 3: independent validation gate VAL (fresh seeds) ----
    if not QA:
        reserve(f"calib-v3-validation-attempt{ATTEMPT}", VAL_NS,
                VAL_NS + sum(VAL_R.values()) - 1)
    val = pool(VAL_NS, VAL_R, "val")
    results, all_pass = [], True
    for key, t in tau.items():
        kind = key.split("|")[0]
        n = int(key.split("|")[1])
        sk = "x" if kind == "x" else ("S" if kind == "S" else f"LR@{key.split('|')[2]}")
        det, tot, inv = 0, 0, 0
        for (nn, s) in val:
            if nn != n:
                continue
            tot += 1
            if s[sk] is None:
                inv += 1
            elif s[sk] >= t:
                det += 1
        lo, hi = wilson_ci(det, tot, 1.959964)
        if kind in ("x", "S"):
            # amendment 5: noise-aware band (fit-quantile noise + val noise)
            ok = 0.035 <= det / tot <= 0.065
        else:
            # amendment 2 (iii): LR strata are level tests with structural
            # size 0.05*e^-E — gate is validity (FPR <= 0.05), not containment
            ok = det / tot <= 0.05
        all_pass &= ok
        results.append(dict(key=key, n=n, reps=tot, fpr=det / tot, invalid=inv,
                            wilson95=[lo, hi], pass_=bool(ok)))
    out["validation"] = dict(
        namespace=f"{VAL_NS}-{VAL_NS+sum(VAL_R.values())-1}",
        rule="amendment 5: x/S strata FPR in [0.035,0.065]; LR strata FPR<=0.05",
        strata=results, verdict="PASS" if all_pass else "FAIL",
        qa1_x_fpr_diag=qa1)
    if not QA:
        mark_consumed(f"calib-v3-validation-attempt{ATTEMPT}")
    write_new(path.replace(".json", "_validated.json"), out)
    print("VAL VERDICT:", "PASS" if all_pass else "FAIL",
          "(QA informational)" if QA else "")
    if not all_pass and not QA:
        for r in results:
            if not r["pass_"]:
                print("  FAIL stratum:", r)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
