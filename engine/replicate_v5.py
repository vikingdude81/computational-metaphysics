"""v5 X99 VERIFICATION-ONLY replication (no registry, no artifacts).

Usage: python replicate_v5.py <dose_artifact.json> <v5_tau.json> <v41_tau.json>
Recomputes every dose row (stream -> stats -> features -> probabilities ->
decisions) and all G5 gate verdicts; bit-compares vs the artifact fields
(atol 1e-12) and prints mismatch totals.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v4_common import Logistic
from v5_common import (ENVS, CELL_KEY, arm_stream, base_row_stats, feats8,
                       feats7p, mcnemar_p, paired_ci, two_prop_ci,
                       wilson_lower)

Z_BONF, Z_WILSON_B, NI_MARGIN = 2.4977, 2.2414, -0.05
HOT = ("E5|n1000", "E3|n10000")
ARMS = ("O1", "O2", "O5", "O7p", "O8")
ATOL = 1e-12


def main():
    dose_p, tau_p, v41_p = sys.argv[1], sys.argv[2], sys.argv[3]
    dose = json.load(open(dose_p))
    a5 = json.load(open(tau_p))
    a41 = json.load(open(v41_p))
    tau = dict(a5["tau"])
    for k, v in a41["tau"].items():
        if k.startswith("O7p|"):
            tau[k] = v
    L8 = {k: Logistic(np.array(m["mu"]), np.array(m["sd"]), np.array(m["w"]),
                      m["b"]) for k, m in a5["o8_models"].items()}
    m7p = {k: Logistic(np.array(m["mu"]), np.array(m["sd"]), np.array(m["w"]),
                       m["b"]) for k, m in a41["o7p_models"].items()}
    fields = ("u", "s2", "s5", "Lhat", "p7p", "p8")
    flags = tuple(f"d_{a}" for a in ARMS)
    n_cmp = n_mis = 0
    rows_by = {}
    for key, rows in dose["cells"].items():
        env, E_, n_ = key.split("|")
        E, n = int(E_[1:]), int(n_[1:])
        keyc = CELL_KEY(E, n)
        Lc = rows[0]["L"]
        mine = []
        for r in rows:
            x = arm_stream(env, E, n, r["seed"])
            b = base_row_stats(x, r["seed"])
            f8 = feats8(x, b["s2"], b["s2"] is None)
            f7 = feats7p(x, Lc)
            p8 = float(L8[f"n{n}"].predict(f8[None, :])[0])
            p7p = float(m7p[keyc].predict(f7[None, :])[0])
            got = dict(u=b["u"], s2=b["s2"], s5=b["s5"], Lhat=b["Lhat"],
                       p7p=p7p, p8=p8)
            d = dict(d_O1=b["u"] <= tau[f"O1|{keyc}"],
                     d_O2=(b["s2"] is not None
                           and b["s2"] >= tau[f"O2|{keyc}"]),
                     d_O5=(b["s5"] is not None
                           and b["s5"] >= tau[f"O5|{keyc}"]),
                     d_O7p=p7p >= tau[f"O7p|{keyc}"],
                     d_O8=p8 >= tau[f"O8|{keyc}"])
            for f in fields:
                a_, c_ = r[f], got[f]
                n_cmp += 1
                if a_ is None or c_ is None:
                    n_mis += (a_ is not c_) if (a_ is None and c_ is None) else 1
                elif abs(a_ - c_) > ATOL:
                    n_mis += 1
            for f in flags:
                n_cmp += 1
                n_mis += bool(bool(r[f]) != bool(d[f]))
            mine.append(d)
        rows_by[key] = mine
        print(f"[rep] {key} done ({n_cmp} cmp, {n_mis} mism)", flush=True)

    def rate(env, keyc, arm):
        rs = rows_by[f"{env}|{keyc}"]
        return float(np.mean([r[f"d_{arm}"] for r in rs])), len(rs)

    def pair(env, keyc, a, b_):
        rs = rows_by[f"{env}|{keyc}"]
        N = len(rs)
        bb = sum(1 for r in rs if r[f"d_{a}"] and not r[f"d_{b_}"])
        cc = sum(1 for r in rs if r[f"d_{b_}"] and not r[f"d_{a}"])
        d, ci = paired_ci(bb, cc, N, z=Z_BONF)
        return ci

    sup = (all(pair("torus", k, "O8", "O2")[0] > 0 for k in HOT)
           and all(pair("torus", k, "O8", "O5")[0] > NI_MARGIN for k in HOT))
    g5a = "ESTABLISHED" if sup else "NOT ESTABLISHED"
    g5b = ("ESTABLISHED" if all(pair("torus", k, "O1", "O2")[0] > 0
                                for k in HOT) else "NOT ESTABLISHED")
    viol = 0
    for a in ARMS:
        for keyc in [CELL_KEY(E, n) for (E, n) in
                     [(E, n) for E in (1, 3, 5, 10) for n in (1000, 10000)]]:
            p1, n1 = rate("torus", keyc, a)
            p2, n2 = rate("wrapped_matched", keyc, a)
            d, ci = two_prop_ci(p1, n1, p2, n2, z=1.96)
            viol += bool(abs(d) >= 0.05 and (ci[0] > 0 or ci[1] < 0))
    g5c = "PASS" if viol == 0 else f"VIOLATION ({viol})"
    above = True
    for a in ("O2", "O5", "O7p", "O8"):
        for keyc in ("E3|n1000", "E3|n10000"):
            p, N = rate("trunc_gauss", keyc, a)
            above &= wilson_lower(int(round(p * N)), N, Z_WILSON_B) > 0.50
    g5d = "ESTABLISHED" if above else "NOT ESTABLISHED"

    reg = dict(G5A=dose["G5A_gate"], G5B=dose["G5B_gate"],
               G5C=dose["G5C_gate"], G5D=dose["G5D_gate"])
    rep = dict(G5A=g5a, G5B=g5b, G5C=g5c, G5D=g5d)
    print(json.dumps(dict(comparisons=n_cmp, mismatches=n_mis,
                          registered_gates=reg, replicated_gates=rep,
                          gates_match=(reg == rep)), indent=1))


if __name__ == "__main__":
    main()
