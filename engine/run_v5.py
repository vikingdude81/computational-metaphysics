"""PREREG v5 DOSE DRAW + GATES — ONE-SHOT (registry + O_EXCL + clean tree).

5 env arms x 8 cells x 400 reps; ns 11400-27399 (contiguous, arm-major).
Observers: O1/O2/O5 (v5 taus), O7′ (frozen v4.1 artifact), O8 blind pooled
(v5 artifact). Gates G5A/G5B/G5C/G5D + exploratory G5E per docs/PREREG_v5.md.
QA mode (V5_QA_MODE=1): ns 920000+, no registry, 25 reps.
"""
import json
import os
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import L_of, reserve, mark_consumed, write_new, sha256_file
from v4_common import CELLS, Logistic, base_stats, o7_features
from v5_common import (ENVS, CELL_KEY, arm_stream, base_row_stats, feats8,
                       feats7p, mcnemar_p, paired_ci, two_prop_ci,
                       wilson_lower)

QA = bool(os.environ.get("V5_QA_MODE"))
DOSE_NS = 11400
REPS = 400
if QA:
    DOSE_NS, REPS = 920000, 25
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
V5_TAU = os.path.join(RES, "calibration_tau_v5_attempt2"
                      + ("_QA" if QA else "") + "_validated.json")
V41_TAU = os.path.join(RES, "calibration_tau_v41_attempt2_QA_validated.json"
                       if QA else "calibration_tau_v41_attempt2_validated.json")
HOT = ("E5|n1000", "E3|n10000")
ARMS = ("O1", "O2", "O5", "O7p", "O8")
Z_BONF = 2.4977
Z_WILSON_B = 2.2414  # one-sided alpha_B=0.0125 (G5D)
NI_MARGIN = -0.05    # G5A non-inferiority: O8 not >5pp worse than O5


def clean_tree():
    r = subprocess.run(["git", "-C", os.path.join(HERE, ".."), "status",
                        "--porcelain"], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "", \
        "working tree not clean at draw time"
    return subprocess.run(["git", "-C", os.path.join(HERE, ".."),
                           "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()


def load_models():
    a5 = json.load(open(V5_TAU))
    a41 = json.load(open(V41_TAU))
    assert a5["label"] == "NULL-CALIBRATION-v5-attempt2" + ("-QA" if QA else "")
    if not QA:
        assert a5["validation"]["verdict"] == "PASS", "VAL5 not PASS — halt"
    assert a41["label"] == "NULL-CALIBRATION-v41" + ("-QA" if QA else "")
    tau = dict(a5["tau"])
    for (E, n) in CELLS:
        keyc = CELL_KEY(E, n)
        tau[f"O7p|{keyc}"] = a41["tau"][f"O7p|{keyc}"]
    L8 = {k: Logistic(np.array(m["mu"]), np.array(m["sd"]), np.array(m["w"]),
                      m["b"]) for k, m in a5["o8_models"].items()}
    m7p = {k: Logistic(np.array(m["mu"]), np.array(m["sd"]), np.array(m["w"]),
                       m["b"]) for k, m in a41["o7p_models"].items()}
    cols = a41["cols"]
    assert cols == [0, 1, 4, 5, 6]
    return tau, L8, m7p, cols


def main():
    head = "QA" if QA else clean_tree()
    tau, L8, m7p, cols = load_models()
    rows_by = {}
    idx = 0
    for env in ENVS:
        for (E, n) in CELLS:
            key = f"{env}|E{E}|n{n}"
            lo = DOSE_NS + idx * REPS
            hi = lo + REPS - 1
            if not QA:
                reserve(f"v5-dose {env} E{E} n{n}", lo, hi)
            Lc = L_of(E, n)
            keyc = CELL_KEY(E, n)
            rows = []
            t0 = time.time()
            for seed in range(lo, hi + 1):
                x = arm_stream(env, E, n, seed)
                b = base_row_stats(x, seed)
                f8 = feats8(x, b["s2"], b["s2"] is None)
                f7 = feats7p(x, Lc)
                if seed == lo:  # bit-identity asserts vs registered full paths
                    full_b = base_stats(x, seed)
                    assert full_b["u"] == b["u"] and full_b["s2"] == b["s2"]
                    assert full_b["s5"] == b["s5"] or (full_b["s5"] is None
                                                       and b["s5"] is None)
                    full = o7_features(x, seed, Lc, full_b)
                    assert np.array_equal(full[[0, 1, 2, 3, 4, 5]], f8), "f8 mismatch"
                    assert np.array_equal(full[list(cols)], f7), "f7p mismatch"
                p8 = float(L8[f"n{n}"].predict(f8[None, :])[0])
                p7p = float(m7p[keyc].predict(f7[None, :])[0])
                r = dict(seed=seed, env=env, E=E, n=n, L=Lc, u=b["u"],
                         s2=b["s2"], s5=b["s5"], Lhat=b["Lhat"],
                         p7p=p7p, p8=p8)
                r["d_O1"] = bool(b["u"] <= tau[f"O1|{keyc}"])
                r["d_O2"] = bool(b["s2"] is not None
                                 and b["s2"] >= tau[f"O2|{keyc}"])
                r["d_O5"] = bool(b["s5"] is not None
                                 and b["s5"] >= tau[f"O5|{keyc}"])
                r["d_O7p"] = bool(p7p >= tau[f"O7p|{keyc}"])
                r["d_O8"] = bool(p8 >= tau[f"O8|{keyc}"])
                rows.append(r)
            print(f"[dose] {key} ({time.time()-t0:.0f}s)", flush=True)
            rows_by[key] = rows
            idx += 1
            if not QA:
                mark_consumed(f"v5-dose {env} E{E} n{n}")

    def rate(env, keyc, arm):
        rs = rows_by[f"{env}|{keyc}"]
        return float(np.mean([r[f"d_{arm}"] for r in rs])), len(rs)

    table = {k: {a: float(np.mean([r[f"d_{a}"] for r in rows_by[k]]))
                 for a in ARMS} for k in rows_by}

    def pair(env, keyc, a, b_):
        rs = rows_by[f"{env}|{keyc}"]
        N = len(rs)
        bb = sum(1 for r in rs if r[f"d_{a}"] and not r[f"d_{b_}"])
        cc = sum(1 for r in rs if r[f"d_{b_}"] and not r[f"d_{a}"])
        d, ci = paired_ci(bb, cc, N, z=Z_BONF)
        return dict(cell=f"{env}|{keyc}", arm_a=a, arm_b=b_, b=bb, c=cc,
                    N=N, delta=d, ci=ci, p_mcnemar=mcnemar_p(bb, cc))

    # ---- G5A blind generalization (torus, hot cells) ----
    g5a = []
    for keyc in HOT:
        g5a.append(pair("torus", keyc, "O8", "O2"))
        g5a.append(pair("torus", keyc, "O8", "O5"))
    sup = (all(p["arm_b"] == "O2" and p["ci"][0] > 0 for p in g5a
               if p["arm_b"] == "O2")
           and all(p["ci"][0] > NI_MARGIN for p in g5a if p["arm_b"] == "O5"))
    g5a_gate = "ESTABLISHED" if sup else "NOT ESTABLISHED"

    # ---- G5B O1 promotion (torus, hot cells, O1-O2) ----
    g5b = [pair("torus", keyc, "O1", "O2") for keyc in HOT]
    g5b_gate = ("ESTABLISHED" if all(p["ci"][0] > 0 for p in g5b)
                else "NOT ESTABLISHED")

    # ---- G5C torus vs wrapped_matched indistinguishability ----
    g5c, viol = [], 0
    for a in ARMS:
        for (E, n) in CELLS:
            keyc = CELL_KEY(E, n)
            p1, n1 = rate("torus", keyc, a)
            p2, n2 = rate("wrapped_matched", keyc, a)
            d, ci = two_prop_ci(p1, n1, p2, n2, z=1.96)
            v = abs(d) >= 0.05 and (ci[0] > 0 or ci[1] < 0)
            viol += v
            g5c.append(dict(arm=a, cell=keyc, p_torus=p1, p_wm=p2,
                            delta=d, ci=ci, violation=bool(v)))
    g5c_gate = "PASS" if viol == 0 else f"VIOLATION ({viol})"

    # ---- G5D signature != mechanism: trap rates on trunc_gauss E3 cells ----
    g5d, all_above = [], True
    for a in ("O2", "O5", "O7p", "O8"):
        for (E, n) in ((3, 1000), (3, 10000)):
            keyc = CELL_KEY(E, n)
            p, N = rate("trunc_gauss", keyc, a)
            lb = wilson_lower(int(round(p * N)), N, Z_WILSON_B)
            ok = lb > 0.50
            all_above &= ok
            g5d.append(dict(arm=a, cell=keyc, rate=p, wilson_lb_9875=lb,
                            above_050=bool(ok)))
    g5d_gate = "ESTABLISHED" if all_above else "NOT ESTABLISHED"

    # ---- G5E exploratory: Lhat recovery torus vs WM ----
    g5e = {}
    for env in ("torus", "wrapped_matched"):
        med = {}
        for (E, n) in CELLS:
            keyc = CELL_KEY(E, n)
            rs = [r for r in rows_by[f"{env}|{keyc}"]
                  if r["Lhat"] is not None]
            med[keyc] = float(np.median([abs(r["Lhat"] - r["L"]) / r["L"]
                                         for r in rs])) if rs else None
        g5e[env] = med

    out = dict(
        label="followup-v5" + ("-QA" if QA else "") + "-2026-12-11",
        prereg="docs/PREREG_v5.md", git_head_at_draw=head,
        v5_tau_sha256=sha256_file(V5_TAU), v41_tau_sha256=sha256_file(V41_TAU),
        z_bonf=Z_BONF, ni_margin=NI_MARGIN, reps=REPS,
        cells=rows_by, rates=table,
        G5A=g5a, G5A_gate=g5a_gate, G5B=g5b, G5B_gate=g5b_gate,
        G5C=g5c, G5C_gate=g5c_gate, G5D=g5d, G5D_gate=g5d_gate,
        G5E_exploratory=g5e,
    )
    path = os.path.join(RES, "followup_v5" + ("-QA" if QA else "")
                        + "_2026-12-11.json")
    write_new(path, out)
    print("SCORECARD:", json.dumps(dict(
        G5A=g5a_gate, G5B=g5b_gate, G5C=g5c_gate, G5D=g5d_gate), indent=1))
    print("RATES(torus):", json.dumps({k: table[k] for k in table
                                       if k.startswith("torus")}, indent=1))


if __name__ == "__main__":
    main()
