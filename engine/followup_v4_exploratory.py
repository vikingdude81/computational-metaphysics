"""EXPLORATORY reanalysis of the v4 dose draw (2026-12-10).

No new seeds: every stream here is deterministically re-derived from
namespaces already consumed and disclosed (FIT 1100000-1111999,
TRAIN 1180000-1187999, DOSE 5000-8199). Nothing is written to the seed
registry; no confirmatory claim may cite this file — v4.1 confirmatory
draws would need fresh namespaces + prereg before any new seed.

Parts:
  S) self-check: recompute O7 p7 per dose row vs artifact (atol 1e-10)
  A) O7 leave-one-out feature ablation (retrain on same pools)
  B) lambda-threshold repair arms O6b (two-sided |lam|), O6c (Bonferroni
     lam-2.5% OR support u-2.5%) evaluated on dose cells; taus fit
     in-sample on the FIT plane-null pool (flag: in-sample FPR).
"""
import os
import sys
import json
import time
import hashlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from observers import axis_stat, axis_loglik, unwrapped_loglik
from v3_common import SIGMA, L_of
from v4_common import (CELLS, GRID40, base_stats, per_L_stats, o7_features,
                       fit_logistic, plane_stream, torus_stream, Logistic)

ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")

FIT_NS = 1100000
FIT_R = {1000: 6000, 10000: 6000}
TRAIN_NS = 1180000
TRAIN_R = 1000
FEAT_NAMES = ["max_abs_x", "mean_x2", "axis40_stat", "axis40_none",
              "frac_ge1", "frac_ge2", "frac_ge_Lc4"]

L_BY_CELL = {(E, n): L_of(E, n) for (E, n) in CELLS}
L_BY_N = {n: sorted(set(L_of(E, nn) for (E, nn) in CELLS if nn == n))
          for n in (1000, 10000)}


def q(vals, p):
    fin = [v for v in vals if v is not None and np.isfinite(v)]
    if not fin:
        return float("-inf")
    return float(np.quantile(np.array(fin), p))


def feats_from_x(x, seed, Lc):
    mx = float(np.max(np.abs(x)))
    s2raw = axis_stat(x, SIGMA, GRID40)
    return np.array([mx,
                     float(np.mean(x * x)),
                     (s2raw if s2raw is not None else 0.0),
                     1.0 if s2raw is None else 0.0,
                     float(np.mean(np.abs(x) >= 1.0)),
                     float(np.mean(np.abs(x) >= 2.0)),
                     float(np.mean(np.abs(x) >= Lc / 4.0))], dtype=float)


def main():
    t_all = time.time()
    # ---------- fit pool: u, lam(Lc), O7 features per cell ----------
    fit = {}   # n -> list of dicts(u, lams{L}, feats_by_L{Lc: vec})
    t0 = time.time()
    for n in (1000, 10000):
        rows = []
        idx = 0
        for r in range(FIT_R[n]):
            seed = FIT_NS + (0 if n == 1000 else FIT_R[1000]) + idx
            idx += 1
            x = plane_stream(n, seed)
            u = 2.0 * float(np.max(np.abs(x)))
            mx = float(np.max(np.abs(x)))
            s2raw = axis_stat(x, SIGMA, GRID40)
            shared = np.array([mx, float(np.mean(x * x)),
                               (s2raw if s2raw is not None else 0.0),
                               1.0 if s2raw is None else 0.0,
                               float(np.mean(np.abs(x) >= 1.0)),
                               float(np.mean(np.abs(x) >= 2.0))])
            lams, feats = {}, {}
            for Lc in L_BY_N[n]:
                la = axis_loglik(x, Lc, SIGMA)
                lams[f"{Lc:.6f}"] = ((la - unwrapped_loglik(x, SIGMA)) / n
                                     if np.isfinite(la) else None)
                f6 = float(np.mean(np.abs(x) >= Lc / 4.0))
                feats[f"{Lc:.6f}"] = np.append(shared, f6)
            rows.append(dict(u=u, lams=lams, feats=feats))
        fit[n] = rows
        print(f"[fit] n={n} done ({time.time()-t0:.0f}s)", flush=True)

    # ---------- train pool: eventful features per cell ----------
    train = {}
    tidx = 0
    t0 = time.time()
    for (E, n) in CELLS:
        Lc = L_BY_CELL[(E, n)]
        Z1 = []
        for r in range(TRAIN_R):
            x = torus_stream(n, Lc, TRAIN_NS + tidx)
            Z1.append(feats_from_x(x, TRAIN_NS + tidx, Lc))
            tidx += 1
        train[f"E{E}|n{n}"] = np.array(Z1)
        print(f"[train] E{E}|n{n} ({time.time()-t0:.0f}s)", flush=True)

    # ---------- A) O7 full + LOO ablations ----------
    models = {}
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        Lc = L_BY_CELL[(E, n)]
        Z0 = np.array([r["feats"][f"{Lc:.6f}"] for r in fit[n]])
        Z1 = train[key]
        for drop in [None] + list(range(7)):
            cols = [j for j in range(7) if j != drop]
            m = fit_logistic(Z0[:, cols], Z1[:, cols])
            p0 = m.predict(Z0[:, cols])
            tau_p = float(np.quantile(p0, 0.95))
            models[f"{key}|drop{drop}"] = dict(model=m, tau_p=tau_p,
                                               cols=cols)
        print(f"[model] {key} (9 variants)", flush=True)

    # ---------- dose rows ----------
    art = json.load(open(os.path.join(RES, "followup_v4_2026-12-10.json")))
    dose_cells = art["cells"]
    selfcheck = dict(n=0, max_abs_diff=0.0)
    out_rates = {}
    for key, rows in dose_cells.items():
        E = int(key.split("|")[0][1:])
        n = int(key.split("|")[1][1:])
        Lc = L_BY_CELL[(E, n)]
        Zs = []
        for row in rows:
            x = torus_stream(n, Lc, row["seed"])
            Zs.append(feats_from_x(x, row["seed"], Lc))
        Zs = np.array(Zs)
        # self-check: registered model p7 vs recomputed
        full = models[f"{key}|dropNone"]
        p_rec = full["model"].predict(Zs[:, full["cols"]])
        for row, pr in zip(rows, p_rec):
            d = abs(float(row["p7"]) - float(pr))
            selfcheck["n"] += 1
            selfcheck["max_abs_diff"] = max(selfcheck["max_abs_diff"], d)
        rates = {}
        for drop in [None] + list(range(7)):
            mm = models[f"{key}|drop{drop}"]
            p = mm["model"].predict(Zs[:, mm["cols"]])
            rates[f"O7drop{drop}"] = float(np.mean(p >= mm["tau_p"]))
        # ---------- B) lambda repair arms on stored lam/u ----------
        lam_v = [row["lam"] for row in rows]
        u_v = [row["u"] for row in rows]
        lam_pool = [r["lams"][f"{Lc:.6f}"] for r in fit[n]]
        u_pool = [r["u"] for r in fit[n]]
        t_abs95 = q([abs(v) for v in lam_pool if v is not None], 0.95)
        t_lam975 = q(lam_pool, 0.975)
        t_u025 = float(np.quantile(u_pool, 0.025))
        rates["O6b"] = float(np.mean([(v is not None and abs(v) >= t_abs95)
                                      for v in lam_v]))
        rates["O6c"] = float(np.mean([
            (v is not None and v >= t_lam975) or (u <= t_u025)
            for v, u in zip(lam_v, u_v)]))
        rates["tau_abs95"] = t_abs95
        rates["tau_lam975"] = t_lam975
        rates["tau_u025"] = t_u025
        # in-sample FPR on fit pool
        fpr_b = float(np.mean([abs(r["lams"][f"{Lc:.6f}"]) >= t_abs95
                               for r in fit[n]
                               if r["lams"][f"{Lc:.6f}"] is not None]))
        fpr_c = float(np.mean([
            (r["lams"][f"{Lc:.6f}"] is not None
             and r["lams"][f"{Lc:.6f}"] >= t_lam975)
            or r["u"] <= t_u025 for r in fit[n]]))
        rates["fpr_O6b_insample"] = fpr_b
        rates["fpr_O6c_insample"] = fpr_c
        out_rates[key] = rates
        print(f"[dose] {key} {json.dumps({k: round(v, 4) if isinstance(v, float) else v for k, v in rates.items()})}", flush=True)
    print(f"[selfcheck] p7 n={selfcheck['n']} max|diff|={selfcheck['max_abs_diff']:.2e}",
          flush=True)

    out = dict(
        label="followup-v4-EXPLORATORY-2026-12-10",
        no_new_seeds=True,
        rederived_from=dict(fit="1100000-1111999", train="1180000-1187999",
                            dose="5000-8199"),
        selfcheck_p7=selfcheck,
        rates=out_rates,
        runtime_s=round(time.time() - t_all, 1),
    )
    path = os.path.join(RES, "followup_v4_exploratory_2026-12-10.json")
    with open(path, "x", encoding="utf-8") as f:
        json.dump(out, f)
    print("wrote", path, "sha256",
          hashlib.sha256(open(path, "rb").read()).hexdigest()[:16])


if __name__ == "__main__":
    main()
