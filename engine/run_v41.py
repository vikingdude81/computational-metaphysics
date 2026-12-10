"""PREREG v4.1 DOSE DRAW + GATES — ONE-SHOT (registry + O_EXCL + clean tree).

ns 8200-11399 (8 cells x 400). Arms: O2, O5 (taus from v4 validated
artifact) + O7′ (fresh v41 validated artifact). Gates HA/HB/HC per
docs/PREREG_v4_1.md. QA mode (V41_QA_MODE=1): ns 890000+, no registry.
"""
import json
import os
import subprocess
import sys
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import (SIGMA, L_of, reserve, mark_consumed, write_new,
                       sha256_file)
from v4_common import (CELLS, HOT, base_stats, o7_features, torus_stream,
                       Logistic)

Z_BONF = 2.4977
MARGIN = 0.15
QA = bool(os.environ.get("V41_QA_MODE"))
CELL_NS = {(E, n): (8200 + i * 400, 8200 + i * 400 + 399)
           for i, (E, n) in enumerate(CELLS)}
QA_CELL_NS = {(E, n): (890000 + i * 50, 890000 + i * 50 + 49)
              for i, (E, n) in enumerate(CELLS)}
if QA:
    CELL_NS = QA_CELL_NS
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
V4_TAU = os.path.join(RES, "calibration_tau_v4_QA_validated.json" if QA
                      else "calibration_tau_v4_attempt1_validated.json")
V41_TAU = os.path.join(RES, "calibration_tau_v41_attempt2_QA_validated.json"
                       if QA else "calibration_tau_v41_attempt2_validated.json")


def clean_tree():
    r = subprocess.run(["git", "-C", os.path.join(HERE, ".."), "status",
                        "--porcelain"], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "", \
        "working tree not clean at draw time"
    return subprocess.run(["git", "-C", os.path.join(HERE, ".."),
                           "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()


def load_taus():
    a4 = json.load(open(V4_TAU))
    a41 = json.load(open(V41_TAU))
    assert a4["label"] == "NULL-CALIBRATION-v4" + ("-QA" if QA else "")
    if not QA:
        assert a4["validation"]["verdict"] == "PASS"
    assert a41["label"] == "NULL-CALIBRATION-v41" + ("-QA" if QA else "")
    if not QA:
        assert a41["validation"]["verdict"] == "PASS", "VAL not PASS — halt"
    tau = {}
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        tau[f"O2|{key}"] = a4["tau"][f"O2|{key}"]
        tau[f"O5|{key}"] = a4["tau"][f"O5|{key}"]
        tau[f"O7p|{key}"] = a41["tau"][f"O7p|{key}"]
    models = {k: Logistic(np.array(m["mu"]), np.array(m["sd"]),
                          np.array(m["w"]), m["b"])
              for k, m in a41["o7p_models"].items()}
    cols = a41["cols"]
    print(f"tau artifacts validated; v4 sha={sha256_file(V4_TAU)[:16]} "
          f"v41 sha={sha256_file(V41_TAU)[:16]}")
    return tau, models, cols


def fast_feats(x, Lc):
    ax = np.abs(x)
    return np.array([float(np.max(ax)), float(np.mean(x * x)),
                     float(np.mean(ax >= 1.0)), float(np.mean(ax >= 2.0)),
                     float(np.mean(ax >= Lc / 4.0))], dtype=float)


def diff_ci(pa, na, pb, nb):
    d = pa - pb
    se = np.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb)
    return d, [d - Z_BONF * se, d + Z_BONF * se]


def main():
    head = "QA" if QA else clean_tree()
    tau, models, cols = load_taus()
    rows_by_cell = {}
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        lo, hi = CELL_NS[(E, n)]
        Lc = L_of(E, n)
        if not QA:
            reserve(f"v41-dose E{E} n{n}", lo, hi)
        rows = []
        t0 = time.time()
        for seed in range(lo, hi + 1):
            x = torus_stream(n, Lc, seed)
            b = base_stats(x, seed)
            ff = fast_feats(x, Lc)
            if seed == lo:   # bit-identity assert vs registered path
                full = o7_features(x, seed, Lc, b)
                assert np.array_equal(full[list(cols)], ff), "feat mismatch"
            p7p = float(models[key].predict(ff[None, :])[0])
            r = dict(seed=seed, E=E, n=n, L=Lc, u=b["u"], s2=b["s2"],
                     s5=b["s5"], p7p=p7p)
            r["d_O2"] = bool(b["s2"] is not None
                             and b["s2"] >= tau[f"O2|{key}"])
            r["d_O5"] = bool(b["s5"] is not None
                             and b["s5"] >= tau[f"O5|{key}"])
            r["d_O7p"] = bool(p7p >= tau[f"O7p|{key}"])
            rows.append(r)
        print(f"cell E={E} n={n} done ({time.time()-t0:.0f}s)", flush=True)
        rows_by_cell[key] = rows
        if not QA:
            mark_consumed(f"v41-dose E{E} n{n}")

    def rate(key, arm):
        return float(np.mean([r[f"d_{arm}"] for r in rows_by_cell[key]]))

    table = {k: {a: rate(k, a) for a in ("O2", "O5", "O7p")}
             for k in rows_by_cell}

    # HA instrument dominance at hot cells (O7p - O2)
    ha = []
    for key in HOT:
        pa = rate(key, "O7p")
        pb = rate(key, "O2")
        d, ci = diff_ci(pa, len(rows_by_cell[key]), pb,
                        len(rows_by_cell[key]))
        excl = ci[0] > 0 or ci[1] < 0
        ha.append(dict(cell=key, p_O7p=pa, p_O2=pb, delta=d, ci9875=ci,
                       excludes_0_positive=bool(ci[0] > 0)))
    ha_gate = ("ESTABLISHED" if all(c["excludes_0_positive"] for c in ha)
               else "NOT ESTABLISHED")

    # HB parity vs O5 at all cells
    hb, inside, outside = [], 0, 0
    for key in table:
        pa, pb = rate(key, "O7p"), rate(key, "O5")
        d, ci = diff_ci(pa, len(rows_by_cell[key]), pb,
                        len(rows_by_cell[key]))
        ver = ("inside" if (abs(d) < MARGIN and ci[0] > -MARGIN
                            and ci[1] < MARGIN)
               else "outside" if (ci[1] < -MARGIN or ci[0] > MARGIN)
               else "overlap")
        inside += ver == "inside"
        outside += ver == "outside"
        hb.append(dict(cell=key, p_O7p=pa, p_O5=pb, delta=d, ci9875=ci,
                       verdict=ver))
    hb_gate = ("SUPPORTED" if inside == 8 else
               "REFUTED" if outside >= 1 else "INCONCLUSIVE")

    # HC monotonicity in E at each n
    hc = {}
    for n in (1000, 10000):
        seq = [rate(f"E{E}|n{n}", "O7p") for E in (1, 3, 5, 10)]
        hc[n] = dict(seq=seq,
                     monotone=bool(all(b >= a for a, b in zip(seq, seq[1:]))))
    hc_gate = "PASS" if all(v["monotone"] for v in hc.values()) else "FAIL"

    out = dict(
        label="followup-v41" + ("-QA" if QA else "") + "-2026-12-10",
        prereg="docs/PREREG_v4_1.md",
        git_head_at_draw=head,
        v4_tau_sha256=sha256_file(V4_TAU),
        v41_tau_sha256=sha256_file(V41_TAU),
        margin=MARGIN, z_bonf=Z_BONF,
        cells=rows_by_cell, rates=table,
        HA=ha, HA_gate=ha_gate, HB=hb, HB_gate=hb_gate,
        HC=hc, HC_gate=hc_gate,
    )
    path = os.path.join(RES, "followup_v41" + ("-QA" if QA else "")
                        + "_2026-12-10.json")
    write_new(path, out)
    print("SCORECARD:", json.dumps(
        dict(table=table, HA_gate=ha_gate, HB_gate=hb_gate, HC_gate=hc_gate),
        indent=1))


if __name__ == "__main__":
    main()
