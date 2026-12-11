"""PREREG v5 CALIBRATION ATTEMPT 2 (Amendment 1).

Deterministically RE-READS consumed FIT plane pool (ns 1252000-1267999; no new
reservation) to compute corrected taus: O1=q05(u), O2=q95(s2), O5=q95(s5),
O8=q95(p8) using the kept TRAIN5 models from attempt-1 artifact
(sha 66f3889c...). NEW validation namespaces only:
  calib-v5-val2  1290400-1306399  plane VAL 2000 per cell
  calib-v5-valp2 1306400-1307999  torus probe 200 per cell
QA mode (V5_QA_MODE=1): ns 915000+, small reps, no registry.
"""
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import SIGMA, reserve, mark_consumed, write_new, sha256_file
from v4_common import CELLS, Logistic, base_stats, o5_stat
from v5_common import CELL_KEY, arm_stream, base_row_stats, feats8

QA = bool(os.environ.get("V5_QA_MODE"))
FIT_NS = 1252000
FIT_R = {1000: 8000, 10000: 8000}
VAL_NS, VALP_NS = 1290400, 1306400
VAL_R = {1000: 2000, 10000: 2000}
VALP_R = 200
if QA:
    FIT_NS, FIT_R = 910000, {1000: 40, 10000: 40}   # QA pool re-read
    VAL_NS, VALP_NS = 915000, 916000
    VAL_R, VALP_R = {1000: 25, 10000: 25}, 10
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
A1 = os.path.join(RES, "calibration_tau_v5" + ("_QA" if QA else "") + ".json")


def main():
    a1 = json.load(open(A1))
    assert a1["label"] == "NULL-CALIBRATION-v5" + ("-QA" if QA else "")
    if not QA:
        assert sha256_file(A1) == ("66f3889c88470ee4739e72dc0202803d66ed533c"
                                   "7fa2e16f6398963fb98f4cfa"), "attempt-1 sha"
    L8 = {k: Logistic(np.array(m["mu"]), np.array(m["sd"]), np.array(m["w"]),
                      m["b"]) for k, m in a1["o8_models"].items()}

    # ---- re-read consumed plane FIT pool; taus ----
    tau, pool_p8 = {}, {}
    for n in (1000, 10000):
        us, s2s, s5s, p8s = [], [], [], []
        t0 = time.time()
        base = FIT_NS + (0 if n == 1000 else FIT_R[1000])
        for i in range(FIT_R[n]):
            x = arm_stream("plane", 1, n, base + i)
            b = base_row_stats(x, base + i)
            if i == 0:
                full = base_stats(x, base)
                assert full["u"] == b["u"] and full["s2"] == b["s2"]
                assert full["s5"] == b["s5"] or (full["s5"] is None
                                                 and b["s5"] is None)
            assert b["s2"] is not None and b["s5"] is not None
            us.append(b["u"]); s2s.append(b["s2"]); s5s.append(b["s5"])
            p8s.append(float(L8[f"n{n}"].predict(
                feats8(x, b["s2"], False)[None, :])[0]))
        print(f"[re-fit] plane pool n={n} ({time.time()-t0:.0f}s)", flush=True)
        pool_p8[n] = np.array(p8s)
        for (E, nn) in CELLS:
            if nn != n:
                continue
            key = CELL_KEY(E, n)
            tau[f"O1|{key}"] = float(np.quantile(us, 0.05))
            tau[f"O2|{key}"] = float(np.quantile(s2s, 0.95))
            tau[f"O5|{key}"] = float(np.quantile(s5s, 0.95))
            tau[f"O8|{key}"] = float(np.quantile(np.array(p8s), 0.95))

    out = dict(label="NULL-CALIBRATION-v5-attempt2" + ("-QA" if QA else ""),
               amendment="docs/PREREG_v5.md DESIGN-AMENDMENT 1",
               supersedes_sha256=sha256_file(A1), sigma=SIGMA,
               namespaces=dict(fit_reread=f"{FIT_NS}-"
                               f"{FIT_NS+sum(FIT_R.values())-1} (consumed"
                               " pool, deterministic re-read)"),
               tau=tau, o8_models=a1["o8_models"],
               o8m_models_exploratory=a1["o8m_models_exploratory"],
               o8_rule="p8 >= tau_O8 (plane FIT q95); p>=0.5 is train diag")
    path = os.path.join(RES, "calibration_tau_v5_attempt2"
                        + ("_QA" if QA else "") + ".json")
    write_new(path, out)

    # ---- VAL2 (new seeds) ----
    if not QA:
        reserve("calib-v5-val2", VAL_NS, VAL_NS + sum(VAL_R.values()) - 1)
    strata, fails = [], []
    for ci, (E, n) in enumerate(CELLS):
        key = CELL_KEY(E, n)
        cnt = dict(O1=0, O2=0, O5=0, O8=0)
        base = VAL_NS + ci * VAL_R[n]
        for i in range(VAL_R[n]):
            x = arm_stream("plane", E, n, base + i)
            b = base_row_stats(x, base + i)
            p8 = float(L8[f"n{n}"].predict(feats8(x, b["s2"],
                                                  b["s2"] is None)[None, :])[0])
            cnt["O1"] += b["u"] <= tau[f"O1|{key}"]
            cnt["O2"] += (b["s2"] is not None and b["s2"] >= tau[f"O2|{key}"])
            cnt["O5"] += (b["s5"] is not None and b["s5"] >= tau[f"O5|{key}"])
            cnt["O8"] += p8 >= tau[f"O8|{key}"]
        for arm in ("O1", "O2", "O5", "O8"):
            fpr = float(cnt[arm] / VAL_R[n])
            ok = bool(0.035 <= fpr <= 0.065)
            strata.append(dict(key=f"{arm}|{key}", fpr=fpr, ok=ok))
            fails += [f"{arm}|{key}"] if not ok else []
        print(f"[val2] {key} " + " ".join(f"{a}={cnt[a]/VAL_R[n]:.4f}"
              for a in ("O1", "O2", "O5", "O8")), flush=True)
    if not QA:
        mark_consumed("calib-v5-val2")

    # ---- VALP2 torus probe (new seeds) ----
    if not QA:
        reserve("calib-v5-valp2", VALP_NS, VALP_NS + 8 * VALP_R - 1)
    probe = {}
    for ci, (E, n) in enumerate(CELLS):
        key = CELL_KEY(E, n)
        hits = 0
        base = VALP_NS + ci * VALP_R
        for i in range(VALP_R):
            x = arm_stream("torus", E, n, base + i)
            b = base_row_stats(x, base + i)
            p8 = float(L8[f"n{n}"].predict(feats8(x, b["s2"],
                                                  b["s2"] is None)[None, :])[0])
            hits += p8 >= tau[f"O8|{key}"]
        probe[key] = float(hits / VALP_R)
        print(f"[valp2] O8 torus hit {key} (tau-calibrated) = {probe[key]:.3f}",
              flush=True)
    if not QA:
        mark_consumed("calib-v5-valp2")
    probe_gate = all(probe[CELL_KEY(E, n)] > 0.5 for (E, n) in CELLS if E == 5)
    out2 = dict(out)
    out2["validation"] = dict(
        verdict="PASS" if (not fails and probe_gate) else "FAIL",
        fails=fails, strata=strata, band=[0.035, 0.065],
        torus_probe=probe, probe_gate_e5=bool(probe_gate),
        namespace=f"{VAL_NS}-{VAL_NS+sum(VAL_R.values())-1}",
        probe_namespace=f"{VALP_NS}-{VALP_NS+8*VALP_R-1}")
    write_new(os.path.join(RES, "calibration_tau_v5_attempt2"
                           + ("_QA" if QA else "") + "_validated.json"), out2)
    print("VAL2 VERDICT:", out2["validation"]["verdict"])


if __name__ == "__main__":
    main()
