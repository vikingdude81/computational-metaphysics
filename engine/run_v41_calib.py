"""PREREG v4.1 CALIBRATION — O7′ fresh plane-null calibration (attempt K).

FIT2 ns 1224000-1235999, TRAIN2 ns 1244000-1251999, VAL2 ns 1236000-1243999
(attempt 2; attempt 1 ns 1200000-1211999 + 1188000-1195999 consumed by a
crashed run — see PREREG_v4_1.md amendment 1; fast feature path asserted
bit-identical per cell). O2/O5 taus are REUSED from the committed v4
validated artifact (see docs/PREREG_v4_1.md contamination argument); this
script writes only the O7′ strata + models.
QA mode (V41_QA_MODE=1): ns 880000+, no registry.
"""
import os
import sys
import json
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import (SIGMA, L_of, reserve, mark_consumed, write_new,
                       sha256_file)
from v4_common import (CELLS, o7_features, plane_stream, torus_stream)

ATTEMPT = 2
FIT_NS = 1224000
VAL_NS = 1236000
TRAIN_NS = 1244000
REPS_FIT = {1000: 6000, 10000: 6000}
VAL_R = {1000: 4000, 10000: 4000}
TRAIN_R = 1000
COLS = (0, 1, 4, 5, 6)          # drop axis40_stat, axis40_none
QA = bool(os.environ.get("V41_QA_MODE"))
if QA:
    FIT_NS, VAL_NS, TRAIN_NS = 880000, 883000, 886000
    REPS_FIT = {1000: 60, 10000: 30}
    VAL_R = {1000: 60, 10000: 30}
    TRAIN_R = 20
HERE = os.path.dirname(os.path.abspath(__file__))
V4_TAU = os.path.join(HERE, "..", "results",
                      "calibration_tau_v4_QA_validated.json" if QA else
                      "calibration_tau_v4_attempt1_validated.json")
L_BY_CELL = {(E, n): L_of(E, n) for (E, n) in CELLS}


def fast_feats(x, Lc):
    """Sliced O7 features [f0,f1,f4,f5,f6] — bit-identical to
    o7_features(...)[COLS]; the dropped features (axis40 stat/flag) are
    the only ones touching base_stats, so this path skips GRID40/400/
    shifted/o5 entirely."""
    ax = np.abs(x)
    return np.array([float(np.max(ax)), float(np.mean(x * x)),
                     float(np.mean(ax >= 1.0)), float(np.mean(ax >= 2.0)),
                     float(np.mean(ax >= Lc / 4.0))], dtype=float)


def feats(n_stream_seed, kind, n, Lc, check=False):
    x = (plane_stream(n, n_stream_seed) if kind == "plane"
         else torus_stream(n, Lc, n_stream_seed))
    ff = fast_feats(x, Lc)
    if check:   # one full-path identity assertion per cell (bit-level)
        from v4_common import base_stats, o7_features
        full = o7_features(x, n_stream_seed, Lc, base_stats(x, n_stream_seed))
        assert np.array_equal(full[list(COLS)], ff), "feature path mismatch"
    return ff


def main():
    v4art = json.load(open(V4_TAU))
    assert v4art["label"] == "NULL-CALIBRATION-v4" + ("-QA" if QA else "")
    if not QA:
        assert v4art["validation"]["verdict"] == "PASS"
    print(f"v4 tau artifact loaded (reused O2/O5 taus); "
          f"sha256={sha256_file(V4_TAU)}")

    if not QA:
        reserve(f"calib-v41-fit-attempt{ATTEMPT}", FIT_NS,
                FIT_NS + sum(REPS_FIT.values()) - 1)
        reserve(f"calib-v41-train-attempt{ATTEMPT}", TRAIN_NS,
                TRAIN_NS + TRAIN_R * len(CELLS) - 1)
    models, tau = {}, {}
    fitZ = {}   # n -> list of per-cell sliced feats + later p
    t0 = time.time()
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        Lc = L_BY_CELL[(E, n)]
        Z0 = []
        idx = 0
        for r in range(REPS_FIT[n]):
            seed = FIT_NS + (0 if n == 1000 else REPS_FIT[1000]) + idx
            idx += 1
            Z0.append(feats(seed, "plane", n, Lc, check=(r == 0)))
        Z1 = []
        tidx = (CELLS.index((E, n)) * TRAIN_R)
        for r in range(TRAIN_R):
            Z1.append(feats(TRAIN_NS + tidx + r, "torus", n, Lc,
                            check=(r == 0)))
        from v4_common import fit_logistic
        m = fit_logistic(np.array(Z0), np.array(Z1))
        p0 = m.predict(np.array(Z0))
        tau[f"O7p|{key}"] = float(np.quantile(p0, 0.95))
        assert np.isfinite(tau[f"O7p|{key}"]), "O7p tau must be finite"
        models[key] = dict(mu=m.mu.tolist(), sd=m.sd.tolist(),
                           w=m.w.tolist(), b=float(m.b),
                           tau_p=tau[f"O7p|{key}"],
                           cols=list(COLS),
                           train_probe_hit=float(np.mean(
                               m.predict(np.array(Z1)) >= tau[f"O7p|{key}"])))
        fitZ[n] = fitZ.get(n, 0)
        print(f"[v41 fit/train] {key} "
              f"(probe hit={models[key]['train_probe_hit']:.3f}) "
              f"({time.time()-t0:.0f}s)", flush=True)

    out = dict(label="NULL-CALIBRATION-v41" + ("-QA" if QA else ""),
               attempt=ATTEMPT, sigma=SIGMA, cols=list(COLS),
               reused_tau_from={"path": os.path.basename(V4_TAU),
                                "sha256": sha256_file(V4_TAU)},
               fit_namespace=f"{FIT_NS}-{FIT_NS+sum(REPS_FIT.values())-1}",
               train_namespace=f"{TRAIN_NS}-{TRAIN_NS+TRAIN_R*len(CELLS)-1}",
               tau=tau, o7p_models=models)
    path = os.path.join(HERE, "..", "results",
                        f"calibration_tau_v41_attempt{ATTEMPT}"
                        + ("_QA" if QA else "") + ".json")
    write_new(path, out)
    if not QA:
        mark_consumed(f"calib-v41-fit-attempt{ATTEMPT}")
        mark_consumed(f"calib-v41-train-attempt{ATTEMPT}")

    if not QA:
        reserve(f"calib-v41-val-attempt{ATTEMPT}", VAL_NS,
                VAL_NS + sum(VAL_R.values()) - 1)
    strata, fails = [], []
    t0 = time.time()
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        Lc = L_BY_CELL[(E, n)]
        m = models[key]
        from v4_common import Logistic
        L = Logistic(np.array(m["mu"]), np.array(m["sd"]),
                     np.array(m["w"]), m["b"])
        ps, idx = [], 0
        for r in range(VAL_R[n]):
            seed = VAL_NS + (0 if n == 1000 else VAL_R[1000]) + idx
            idx += 1
            ps.append(float(L.predict(feats(seed, "plane", n, Lc)[None, :])[0]))
        fpr = float(np.mean(np.array(ps) >= m["tau_p"]))
        ok = 0.035 <= fpr <= 0.065
        strata.append(dict(key=f"O7p|{key}", fpr=fpr, ok=ok))
        if not ok:
            fails.append(f"O7p|{key}")
        print(f"[v41 val] O7p|{key} fpr={fpr:.4f} {'ok' if ok else 'FAIL'} "
              f"({time.time()-t0:.0f}s)", flush=True)
    out2 = dict(out)
    out2["validation"] = dict(verdict="PASS" if not fails else "FAIL",
                              fails=fails, strata=strata,
                              band=[0.035, 0.065],
                              namespace=f"{VAL_NS}-{VAL_NS+sum(VAL_R.values())-1}")
    path2 = os.path.join(HERE, "..", "results",
                         f"calibration_tau_v41_attempt{ATTEMPT}"
                         + ("_QA" if QA else "") + "_validated.json")
    write_new(path2, out2)
    if not QA:
        mark_consumed(f"calib-v41-val-attempt{ATTEMPT}")
    print("VAL VERDICT:", out2["validation"]["verdict"])


if __name__ == "__main__":
    main()
