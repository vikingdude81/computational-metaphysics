"""PREREG v5 CALIBRATION — taus (O1/O2/O5 plane pools), O8 blind pooled
learner models, O8m exploratory contrast learner, VAL5 gates.

Namespaces (non-QA, reserved before drawing):
  FIT5    1252000-1267999  plane pools 8000 per n
  TRAIN5  1268000-1271199  O8 pools: per n, cells E1/E10 x (400 plane + 400 torus)
  TRAIN5m 1271200-1272799  O8m pools (exploratory): per n, E3/E5 x (400 WM + 400 torus)
  VAL5    1272800-1288799  plane VAL 2000 per cell
  VAL5p   1288800-1290399  torus VAL probe 200 per cell
QA mode (V5_QA_MODE=1): ns 910000+, no registry, small reps.
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import SIGMA, L_of, reserve, mark_consumed, write_new, sha256_file
from v4_common import CELLS, base_stats, o7_features, o5_stat, fit_logistic
from v5_common import (CELL_KEY, arm_stream, base_row_stats, feats8,
                       o5_stat_Lhat)

QA = bool(os.environ.get("V5_QA_MODE"))
FIT_NS, TRAIN_NS, TRAINM_NS, VAL_NS, VALP_NS = (
    1252000, 1268000, 1271200, 1272800, 1288800)
FIT_R = {1000: 8000, 10000: 8000}
TRAIN_R = 400
TRAINM_R = 200
VAL_R = {1000: 2000, 10000: 2000}
VALP_R = 200
TRAIN_CELLS = ((1, 1000), (1, 10000), (10, 1000), (10, 10000))
TRAINM_CELLS = ((3, 1000), (3, 10000), (5, 1000), (5, 10000))
if QA:
    FIT_NS, TRAIN_NS, TRAINM_NS, VAL_NS, VALP_NS = (910000, 911000, 912000,
                                                    913000, 914000)
    FIT_R = {1000: 40, 10000: 40}
    TRAIN_R, TRAINM_R = 10, 5
    VAL_R, VALP_R = {1000: 25, 10000: 25}, 10
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")


def stats_for(env, E, n, seed, check=False):
    x = arm_stream(env, E, n, seed)
    b = base_row_stats(x, seed)
    if check:  # registered-path bit-identity (first stream per group)
        full = base_stats(x, seed)
        assert np.array_equal(np.array([full["u"]]), np.array([b["u"]])), "u"
        assert (full["s2"] == b["s2"]) or (full["s2"] is None
                                           and b["s2"] is None), "s2"
        ref = o5_stat(x)
        got = b["s5"]
        assert (ref == got) or (ref is None and got is None), "s5"
    return x, b


def feats8_for(env, E, n, seed, b):
    x = arm_stream(env, E, n, seed)
    f8 = feats8(x, b["s2"], b["s2"] is None)
    return f8


def main():
    # ---- FIT: plane pools -> taus for O1/O2/O5 (per-n pools) ----
    if not QA:
        reserve("calib-v5-fit", FIT_NS,
                FIT_NS + sum(FIT_R.values()) - 1)
    pools = {}
    for n in (1000, 10000):
        us, s2s, s5s = [], [], []
        t0 = time.time()
        base = FIT_NS + (0 if n == 1000 else FIT_R[1000])
        for i in range(FIT_R[n]):
            _, b = stats_for("plane", 1, n, base + i, check=(i == 0))
            assert b["s2"] is not None and b["s5"] is not None, "plane FIT stat None"
            us.append(b["u"]); s2s.append(b["s2"]); s5s.append(b["s5"])
        pools[n] = (np.array(us), np.array(s2s), np.array(s5s))
        print(f"[fit] plane pool n={n} ({time.time()-t0:.0f}s)", flush=True)
    tau = {}
    for (E, n) in CELLS:
        key = CELL_KEY(E, n)
        us, s2s, s5s = pools[n]
        tau[f"O1|{key}"] = float(np.quantile(us, 0.95))
        tau[f"O2|{key}"] = float(np.quantile(s2s, 0.95))
        tau[f"O5|{key}"] = float(np.quantile(s5s, 0.95))
    if not QA:
        mark_consumed("calib-v5-fit")

    # ---- TRAIN5: O8 blind pooled learner (one model per n, train cells E1/E10)
    if not QA:
        reserve("calib-v5-train", TRAIN_NS, TRAIN_NS + 4 * 2 * TRAIN_R - 1)
    o8_models = {}
    for n in (1000, 10000):
        Z0, Z1 = [], []
        base = TRAIN_NS + (0 if n == 1000 else 2 * 2 * TRAIN_R)
        for j, (E, _) in enumerate(((1, n), (10, n))):
            blk = base + j * (2 * TRAIN_R)
            for i in range(TRAIN_R):
                _, b = stats_for("plane", E, n, blk + i, check=(i == 0 and j == 0))
                Z0.append(feats8_for("plane", E, n, blk + i, b))
                _, b1 = stats_for("torus", E, n, blk + TRAIN_R + i)
                Z1.append(feats8_for("torus", E, n, blk + TRAIN_R + i, b1))
        m = fit_logistic(np.array(Z0), np.array(Z1))
        p1 = m.predict(np.array(Z1))
        o8_models[f"n{n}"] = dict(mu=m.mu.tolist(), sd=m.sd.tolist(),
                                  w=m.w.tolist(), b=float(m.b),
                                  train_hit=float(np.mean(p1 >= 0.5)))
        print(f"[train] O8 n={n} probe hit={o8_models[f'n{n}']['train_hit']:.3f}",
              flush=True)
    if not QA:
        mark_consumed("calib-v5-train")

    # ---- TRAIN5m: O8m exploratory torus-vs-WM contrast learner ----
    if not QA:
        reserve("calib-v5-trainm", TRAINM_NS,
                TRAINM_NS + 4 * 2 * TRAINM_R - 1)
    o8m_models = {}
    for n in (1000, 10000):
        Z0, Z1 = [], []
        base = TRAINM_NS + (0 if n == 1000 else 2 * 2 * TRAINM_R)
        for j, (E, _) in enumerate(((3, n), (5, n))):
            blk = base + j * (2 * TRAINM_R)
            for i in range(TRAINM_R):
                _, b = stats_for("wrapped_matched", E, n, blk + i)
                Z0.append(feats8_for("wrapped_matched", E, n, blk + i, b))
                _, b1 = stats_for("torus", E, n, blk + TRAINM_R + i)
                Z1.append(feats8_for("torus", E, n, blk + TRAINM_R + i, b1))
        m = fit_logistic(np.array(Z0), np.array(Z1))
        p1 = m.predict(np.array(Z1))
        p0 = m.predict(np.array(Z0))
        o8m_models[f"n{n}"] = dict(mu=m.mu.tolist(), sd=m.sd.tolist(),
                                   w=m.w.tolist(), b=float(m.b),
                                   train_hit=float(np.mean(p1 >= 0.5)),
                                   train_fpr=float(np.mean(p0 >= 0.5)))
        print(f"[trainm] O8m n={n} hit={o8m_models[f'n{n}']['train_hit']:.3f} "
              f"fpr={o8m_models[f'n{n}']['train_fpr']:.3f}", flush=True)
    if not QA:
        mark_consumed("calib-v5-trainm")

    out = dict(label="NULL-CALIBRATION-v5" + ("-QA" if QA else ""),
               sigma=SIGMA, namespaces=dict(
                   fit=f"{FIT_NS}-{FIT_NS+sum(FIT_R.values())-1}",
                   train=f"{TRAIN_NS}-{TRAIN_NS+4*2*TRAIN_R-1}",
                   trainm=f"{TRAINM_NS}-{TRAINM_NS+4*2*TRAINM_R-1}"),
               tau=tau, o8_models=o8_models,
               o8m_models_exploratory=o8m_models,
               o8_rule="p>=0.5 fixed; features = O7 cols[0..5] (no cell-L feature)")
    path = os.path.join(RES, "calibration_tau_v5" + ("_QA" if QA else "") + ".json")
    write_new(path, out)

    # ---- VAL5 ----
    if not QA:
        reserve("calib-v5-val", VAL_NS, VAL_NS + sum(VAL_R.values()) - 1)
    strata, fails = [], []
    for (E, n) in CELLS:
        key = CELL_KEY(E, n)
        cnt = dict(O1=0, O2=0, O5=0, O8=0)
        base = VAL_NS + ((CELLS.index((E, n))) * VAL_R[n])
        for i in range(VAL_R[n]):
            _, b = stats_for("plane", E, n, base + i, check=(i == 0))
            f8 = feats8_for("plane", E, n, base + i, b)
            from v4_common import Logistic
            m8 = o8_models[f"n{n}"]
            p8 = float(Logistic(np.array(m8["mu"]), np.array(m8["sd"]),
                                np.array(m8["w"]), m8["b"])
                       .predict(f8[None, :])[0])
            cnt["O1"] += b["u"] <= tau[f"O1|{key}"]
            cnt["O2"] += (b["s2"] is not None and b["s2"] >= tau[f"O2|{key}"])
            cnt["O5"] += (b["s5"] is not None and b["s5"] >= tau[f"O5|{key}"])
            cnt["O8"] += p8 >= 0.5
        for arm in ("O1", "O2", "O5", "O8"):
            fpr = float(cnt[arm] / VAL_R[n])
            ok = bool(0.035 <= fpr <= 0.065)
            strata.append(dict(key=f"{arm}|{key}", fpr=fpr, ok=ok))
            fails += [f"{arm}|{key}"] if not ok else []
        print(f"[val] {key} " + " ".join(f"{a}={cnt[a]/VAL_R[n]:.4f}"
              for a in ("O1", "O2", "O5", "O8")), flush=True)
    if not QA:
        mark_consumed("calib-v5-val")

    # ---- VAL5 probe: O8 hit on fresh torus at ALL cells (sanity gate) ----
    if not QA:
        reserve("calib-v5-valp", VALP_NS, VALP_NS + 8 * VALP_R - 1)
    probe = {}
    for (E, n) in CELLS:
        key = CELL_KEY(E, n)
        hits = 0
        base = VALP_NS + CELLS.index((E, n)) * VALP_R
        from v4_common import Logistic
        m8 = o8_models[f"n{n}"]
        L8 = Logistic(np.array(m8["mu"]), np.array(m8["sd"]),
                      np.array(m8["w"]), m8["b"])
        for i in range(VALP_R):
            _, b = stats_for("torus", E, n, base + i)
            f8 = feats8_for("torus", E, n, base + i, b)
            hits += float(L8.predict(f8[None, :])[0]) >= 0.5
        probe[key] = hits / VALP_R
        print(f"[valp] O8 torus hit {key} = {probe[key]:.3f}", flush=True)
    if not QA:
        mark_consumed("calib-v5-valp")
    probe_gate = all(probe[f"E{E}|n{n}"] > 0.5
                     for (E, n) in CELLS if E == 5)
    out2 = dict(out)
    out2["validation"] = dict(
        verdict="PASS" if (not fails and probe_gate) else "FAIL",
        fails=fails, strata=strata, band=[0.035, 0.065],
        torus_probe=probe, probe_gate_e5=bool(probe_gate),
        namespace=f"{VAL_NS}-{VAL_NS+sum(VAL_R.values())-1}",
        probe_namespace=f"{VALP_NS}-{VALP_NS+8*VALP_R-1}")
    path2 = os.path.join(RES, "calibration_tau_v5" + ("_QA" if QA else "")
                         + "_validated.json")
    write_new(path2, out2)
    print("VAL VERDICT:", out2["validation"]["verdict"])


if __name__ == "__main__":
    main()
