"""PREREG v4 CALIBRATION — fit + train + independent validation. ONE-SHOT.

Pools (plane nulls shared across E at fixed n; O6/O7 stats per cell):
  FIT  ns 1100000-1111999  (n1000 6000, n10000 6000)
  TRAIN-EVENTFUL ns 1180000-1187999 (1000 per cell, O7 labels=1)
  VAL  ns 1112000-1119999  (n1000 4000, n10000 4000)
QA mode (V4_QA_MODE=1): ns 850000+, no registry, scratch artifact.
VAL band gate per (cell,arm): FPR in [0.035,0.065]; escape for tau=-inf
strata: FPR <= 1.5*(1-E/n)^n (prereg conservative-FPR note).
"""
import datetime
import json
import os
import sys
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import (SIGMA, L_of, wilson_ci, reserve, mark_consumed,
                       write_new)
from v4_common import (CELLS, ARMS, GRID40, GRID_NAME40, tau_key,
                       base_stats, per_L_stats, o7_features, fit_logistic,
                       plane_stream, torus_stream, decide, Logistic)

ATTEMPT = 1
FIT_NS = 1100000
VAL_NS = 1112000
TRAIN_NS = 1180000
REPS_FIT = {1000: 6000, 10000: 6000}
VAL_R = {1000: 4000, 10000: 4000}
TRAIN_R = 1000
QA = bool(os.environ.get("V4_QA_MODE"))
if QA:
    FIT_NS, VAL_NS, TRAIN_NS = 850000, 856000, 860000
    REPS_FIT = {1000: 60, 10000: 30}
    VAL_R = {1000: 60, 10000: 30}
    TRAIN_R = 20
HERE = os.path.dirname(os.path.abspath(__file__))
L_BY_CELL = {(E, n): L_of(E, n) for (E, n) in CELLS}
L_BY_N = {n: sorted(set(L_of(E, nn) for (E, nn) in CELLS if nn == n))
          for n in (1000, 10000)}


def null_pool(ns, counts, label):
    """Per stream: base stats + per-L lam (E-dependent arms O6/O7 use Lc)."""
    rows = []
    idx = 0
    t0 = time.time()
    for n in (1000, 10000):
        for r in range(counts[n]):
            seed = ns + idx
            idx += 1
            x = plane_stream(n, seed)
            b = base_stats(x, seed)
            lams = {f"{L:.6f}": per_L_stats(x, L)[0] for L in L_BY_N[n]}
            rows.append((n, seed, b, lams))
        print(f"[{label}] n={n} done ({time.time()-t0:.0f}s)", flush=True)
    return rows


def feat_row(n, seed, b, Lc):
    x = plane_stream(n, seed)
    return o7_features(x, seed, Lc, b)


def q95(vals_or_none):
    """95th pct over the extended reals (None/-inf => -inf mass).
    Returns -inf when >=95% of mass is at -inf (conservative escape path)."""
    fin = [v for v in vals_or_none if v is not None and np.isfinite(v)]
    m = len(vals_or_none)
    if not fin:
        return float("-inf")
    q_inf = 1.0 - len(fin) / m
    if q_inf >= 0.95:
        return float("-inf")
    q = (0.95 - q_inf) / (1.0 - q_inf)
    return float(np.quantile(fin, q))


def main():
    if not QA:
        reserve(f"calib-v4-fit-attempt{ATTEMPT}", FIT_NS,
                FIT_NS + sum(REPS_FIT.values()) - 1)
        reserve(f"calib-v4-train-attempt{ATTEMPT}", TRAIN_NS,
                TRAIN_NS + TRAIN_R * len(CELLS) - 1)
    fit = null_pool(FIT_NS, REPS_FIT, "fit")

    tau, strat = {}, []
    # E-independent arms: taus computed per n, replicated to each cell key
    per_n_tau = {}
    for n in (1000, 10000):
        rows = [(s) for (nn, sd, s, lm) in fit if nn == n]
        per_n_tau[n] = {
            "O1": float(np.quantile([b["u"] for b in rows], 0.05)),
            "O2": q95([b["s2"] for b in rows]),
            "O3": q95([b["s3"] for b in rows]),
            "O4": q95([b["s4"] for b in rows]),
            "O5": q95([b["s5"] for b in rows]),
        }
    # O7 models per cell + O6 taus
    models = {}
    tidx = 0
    for (E, n) in CELLS:
        Lc = L_BY_CELL[(E, n)]
        key = f"E{E}|n{n}"
        tau[f"O6|{key}"] = q95([lm[f"{Lc:.6f}"] for (nn, sd, b, lm) in fit
                                if nn == n])
        Z0 = [feat_row(n, sd, b, Lc) for (nn, sd, b, lm) in fit if nn == n]
        Z1 = []
        for r in range(TRAIN_R):
            x = torus_stream(n, Lc, TRAIN_NS + tidx)
            b = base_stats(x, TRAIN_NS + tidx)
            Z1.append(o7_features(x, TRAIN_NS + tidx, Lc, b))
            tidx += 1
        model = fit_logistic(Z0, Z1)
        p0 = model.predict(np.array(Z0))
        tau[f"O7|{key}"] = float(np.quantile(p0, 0.95))
        models[key] = dict(mu=model.mu.tolist(), sd=model.sd.tolist(),
                           w=model.w.tolist(), b=float(model.b),
                           tau_p=tau[f"O7|{key}"],
                           train_auc_probe=float(np.mean(
                               model.predict(np.array(Z1)) >=
                               tau[f"O7|{key}"])))
        print(f"O7 trained {key} (probe eventful-hit={models[key]['train_auc_probe']:.3f})",
              flush=True)
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        for arm in ("O1", "O2", "O3", "O4", "O5"):
            tau[f"{arm}|{key}"] = per_n_tau[n][arm]
    for k, t in tau.items():
        strat.append(dict(key=k, tau=t, rule=("unconditional-5th-pct"
                                              if k.startswith("O1")
                                              else "unconditional-95th-pct")))

    out = dict(label="NULL-CALIBRATION-v4" + ("-QA" if QA else ""),
               generated=datetime.datetime.now().isoformat(timespec="seconds"),
               sigma=SIGMA, grid=GRID_NAME40, attempt=ATTEMPT,
               prereg="docs/PREREG_v4.md",
               null="plane iid N(0,sigma) (design-amendment 0)",
               fit_namespace=f"{FIT_NS}-{FIT_NS+sum(REPS_FIT.values())-1}",
               train_namespace=f"{TRAIN_NS}-{TRAIN_NS+TRAIN_R*len(CELLS)-1}",
               tau=tau, strata=strat, o7_models=models,
               validation=dict(status="PENDING"))
    path = os.path.join(HERE, "..", "results",
                        "calibration_tau_v4_QA.json" if QA else
                        f"calibration_tau_v4_attempt{ATTEMPT}.json")
    write_new(path, out)
    if not QA:
        mark_consumed(f"calib-v4-fit-attempt{ATTEMPT}")
        mark_consumed(f"calib-v4-train-attempt{ATTEMPT}")

    # ---- independent validation ----
    if not QA:
        reserve(f"calib-v4-val-attempt{ATTEMPT}", VAL_NS,
                VAL_NS + sum(VAL_R.values()) - 1)
    val = null_pool(VAL_NS, VAL_R, "val")
    tau_map = {k: v for k, v in tau.items()}
    results, all_pass = [], True
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        Lc = L_BY_CELL[(E, n)]
        rows = [(sd, b, lm) for (nn, sd, b, lm) in val if nn == n]
        p7s = {}
        for (sd, b, lm) in rows:
            m = models[key]
            mod = Logistic(np.array(m["mu"]), np.array(m["sd"]),
                           np.array(m["w"]), m["b"])
            p7s[sd] = float(mod.predict(
                feat_row(n, sd, b, Lc)[None, :])[0])
        for arm in ARMS:
            det = 0
            for (sd, b, lm) in rows:
                lam = lm[f"{Lc:.6f}"]
                p7 = p7s[sd]
                if decide(arm, E, n, b, lam, p7, tau_map):
                    det += 1
            fpr = det / len(rows)
            t = tau_map[tau_key(arm, E, n)]
            lo, hi = wilson_ci(det, len(rows), 1.959964)
            escape = (t == float("-inf") and
                      fpr <= 1.5 * (1.0 - E / n) ** n)
            ok = (0.035 <= fpr <= 0.065) or escape
            all_pass &= ok
            results.append(dict(key=tau_key(arm, E, n), fpr=fpr,
                                invalid=0, wilson95=[lo, hi],
                                conservative_escape=bool(escape),
                                pass_=bool(ok)))
    out["validation"] = dict(
        namespace=f"{VAL_NS}-{VAL_NS+sum(VAL_R.values())-1}",
        rule="band [0.035,0.065]; escape tau=-inf & fpr<=1.5*(1-E/n)^n",
        strata=results, verdict="PASS" if all_pass else "FAIL")
    if not QA:
        mark_consumed(f"calib-v4-val-attempt{ATTEMPT}")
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
