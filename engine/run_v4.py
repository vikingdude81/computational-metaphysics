"""PREREG v4 DOSE DRAW + GATES — ONE-SHOT (registry + O_EXCL + clean tree).

ns 5000-8199 (8 cells x 400). Loads results/calibration_tau_v4_attempt{K}
_validated.json with full schema validation (56 strata, O7 models).
Gates G4-B..G4-G per docs/PREREG_v4.md.
"""
import datetime
import json
import os
import subprocess
import sys
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import (SIGMA, L_of, wilson_ci, reserve, mark_consumed,
                       write_new, sha256_file)
from v4_common import (CELLS, ARMS, ARMS_CONF, HOT, GRID_NAME40, L2,
                       tau_key, base_stats, per_L_stats, o7_features,
                       plane_stream, torus_stream, true_events_x,
                       decide, Logistic)

ATTEMPT = 1
Z_BONF = 2.4977
MARGIN = 0.15
QA = bool(os.environ.get("V4_QA_MODE"))   # ns 870000+, no registry, QA artifact
CELL_NS = {(E, n): (5000 + i * 400, 5000 + i * 400 + 399)
           for i, (E, n) in enumerate(CELLS)}
QA_CELL_NS = {(E, n): (870000 + i * 50, 870000 + i * 50 + 49)
              for i, (E, n) in enumerate(CELLS)}
if QA:
    CELL_NS = QA_CELL_NS
HERE = os.path.dirname(os.path.abspath(__file__))
TAU_PATH = os.path.join(HERE, "..", "results",
                        "calibration_tau_v4_QA_validated.json" if QA else
                        f"calibration_tau_v4_attempt{ATTEMPT}_validated.json")


def load_tau():
    with open(TAU_PATH) as f:
        art = json.load(f)
    assert art["label"] == "NULL-CALIBRATION-v4" + ("-QA" if QA else ""), \
        "wrong tau artifact label"
    assert art["sigma"] == SIGMA and art["grid"] == GRID_NAME40
    expected = {tau_key(a, E, n) for (E, n) in CELLS for a in ARMS}
    assert set(art["tau"]) == expected, "tau stratum set mismatch (schema fail)"
    for k, v in art["tau"].items():
        assert isinstance(v, float) and not (v != v), f"tau {k} not a float"
        if v == float("-inf"):
            pass  # legitimate conservative escape (>=95% invalid mass)
    if not QA:
        assert art["validation"]["verdict"] == "PASS", "VAL not PASS — halt"
    assert set(art["o7_models"]) == {f"E{E}|n{n}" for (E, n) in CELLS}
    print(f"tau artifact schema-validated; sha256={sha256_file(TAU_PATH)}")
    return art


def clean_tree():
    r = subprocess.run(["git", "-C", os.path.join(HERE, ".."), "status",
                        "--porcelain"], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "", \
        "working tree not clean at draw time"
    return subprocess.run(["git", "-C", os.path.join(HERE, ".."),
                           "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()


def diff_ci(pa, na, pb, nb):
    d = pa - pb
    se = np.sqrt(pa * (1 - pa) / na + pb * (1 - pb) / nb)
    return d, [d - Z_BONF * se, d + Z_BONF * se]


def main():
    head = "QA" if QA else clean_tree()
    art = load_tau()
    tau = art["tau"]
    models = {k: Logistic(np.array(m["mu"]), np.array(m["sd"]),
                          np.array(m["w"]), m["b"])
              for k, m in art["o7_models"].items()}
    rows_by_cell = {}
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        lo, hi = CELL_NS[(E, n)]
        Lc = L_of(E, n)
        if not QA:
            reserve(f"v4-dose E{E} n{n}", lo, hi)
        rows = []
        t0 = time.time()
        for seed in range(lo, hi + 1):
            x = torus_stream(n, Lc, seed)
            b = base_stats(x, seed)
            lam, _ = per_L_stats(x, Lc)
            p7 = float(models[key].predict(
                o7_features(x, seed, Lc, b)[None, :])[0])
            r = dict(seed=seed, E=E, n=n, L=Lc,
                     events_x=true_events_x(seed, n, Lc),
                     u=b["u"], s2=b["s2"], s3=b["s3"], s4=b["s4"],
                     s5=b["s5"], lam=lam, p7=p7)
            for arm in ARMS:
                r[f"d_{arm}"] = decide(arm, E, n, b, lam, p7, tau)
            rows.append(r)
        print(f"cell E={E} n={n} done ({time.time()-t0:.0f}s)", flush=True)
        rows_by_cell[key] = rows
        if not QA:
            mark_consumed(f"v4-dose E{E} n{n}")

    def rate(key, arm):
        return float(np.mean([r[f"d_{arm}"] for r in rows_by_cell[key]]))

    # ---- G4-B architecture effect at hot cells (O2 vs O5) ----
    g4b = []
    for key in HOT:
        a = rows_by_cell[key]
        pa = rate(key, "O2")
        pb = rate(key, "O5")
        d, ci = diff_ci(pa, len(a), pb, len(a))
        excl = ci[0] > 0 or ci[1] < 0
        g4b.append(dict(cell=key, p_O2=pa, p_O5=pb, delta=d,
                        ci9875=ci, excludes_0=bool(excl)))
    g4b_gate = ("ESTABLISHED" if any(c["excludes_0"] for c in g4b)
                else "NOT ESTABLISHED")

    # ---- G4-C resonance abatement (O3/O4 vs O5 at hot cells) ----
    g4c, inside, outside = [], 0, 0
    for key in HOT:
        a = rows_by_cell[key]
        for arm in ("O3", "O4"):
            pa, pb = rate(key, arm), rate(key, "O5")
            d, ci = diff_ci(pa, len(a), pb, len(a))
            ver = ("inside" if (abs(d) < MARGIN and ci[0] > -MARGIN
                                and ci[1] < MARGIN)
                   else "outside" if (ci[1] < -MARGIN or ci[0] > MARGIN)
                   else "overlap")
            inside += ver == "inside"
            outside += ver == "outside"
            g4c.append(dict(cell=key, arm=arm, p_a=pa, p_O5=pb, delta=d,
                            ci9875=ci, verdict=ver))
    g4c_gate = ("SUPPORTED" if inside >= 3 else
                "REFUTED" if outside >= 1 else "INCONCLUSIVE")

    # ---- G4-D E-sufficiency under O5 (G1 structure verbatim) ----
    g4d = []
    for E in (1, 3, 5, 10):
        ka, kb = f"E{E}|n1000", f"E{E}|n10000"
        pa, pb = rate(ka, "O5"), rate(kb, "O5")
        d, ci = diff_ci(pa, len(rows_by_cell[ka]), pb,
                        len(rows_by_cell[kb]))
        ver = ("inside" if (abs(d) < MARGIN and ci[0] > -MARGIN
                            and ci[1] < MARGIN)
               else "outside" if (ci[1] < -MARGIN or ci[0] > MARGIN)
               else "overlap")
        g4d.append(dict(E=E, p_n1000=pa, p_n10000=pb, delta=d,
                        ci9875=ci, verdict=ver))
    g4d_gate = ("E-SUFFICIENCY SUPPORTED (O5)"
                if all(c["verdict"] == "inside" for c in g4d)
                else "E-SUFFICIENCY REFUTED (O5)"
                if any(c["verdict"] == "outside" for c in g4d)
                else "INCONCLUSIVE")

    # ---- G4-E monotonicity (O5; O2 contrast) ----
    g4e = {}
    for arm in ("O5", "O2"):
        for n in (1000, 10000):
            vals = [rate(f"E{E}|n{n}", arm) for E in (1, 3, 5, 10)]
            g4e[f"{arm}|n{n}"] = dict(
                rates=vals,
                monotone_nondecreasing=all(b >= a - 1e-12
                                           for a, b in zip(vals, vals[1:])))

    # ---- G4-F oracle ceiling (O6 vs 1-e^-E) ----
    g4f, sup = [], 0
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        pr = rate(key, "O6")
        ceil = 1.0 - np.exp(-float(E))
        d, ci = diff_ci(pr, len(rows_by_cell[key]), ceil, 10 ** 9)
        ver = (ci[0] > -MARGIN and ci[1] < MARGIN)
        sup += ver
        g4f.append(dict(cell=key, p_O6=pr, ceiling=float(ceil),
                        delta=d, ci9875=ci, inside=bool(ver)))
    g4f_gate = f"{sup}/8 cells inside +/-15pp"

    # ---- G4-G learned parity (exploratory) ----
    g4g, cnt = [], 0
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        ok = rate(key, "O7") >= rate(key, "O5") - MARGIN
        cnt += ok
        g4g.append(dict(cell=key, p_O7=rate(key, "O7"),
                        p_O5=rate(key, "O5"), pass_=bool(ok)))

    # ---- arm-by-cell rate table + zero-event diagnostics (report only) ----
    table, diag = {}, {}
    for (E, n) in CELLS:
        key = f"E{E}|n{n}"
        table[key] = {a: rate(key, a) for a in ARMS}
        table[key]["invalid_O2"] = float(np.mean(
            [r["s2"] is None for r in rows_by_cell[key]]))
        z = [r for r in rows_by_cell[key] if r["events_x"] == 0]
        diag[key] = dict(zero_event_seeds=len(z),
                         zero_event_O2_fires=(
                             float(np.mean([r["d_O2"] for r in z]))
                             if z else None))

    g4g_gate = f"{cnt}/8 (exploratory)"
    store = dict(
        label="FOLLOWUP-V4-OBSERVER-BATTERY",
        generated=datetime.datetime.now().isoformat(timespec="seconds"),
        prereg="docs/PREREG_v4.md", git_head_at_draw=head,
        tau_artifact_sha256=sha256_file(TAU_PATH),
        sigma=SIGMA, L2=L2, grid=GRID_NAME40, hot_cells=list(HOT),
        margin=MARGIN, z_bonf=Z_BONF,
        law="L(E,n)=2*sigma*Phi^-1(1-E/(2n)); cells per PREREG v4",
        cells=rows_by_cell, rates=table, zero_event_diag=diag,
        G4B=dict(cells=g4b, gate=g4b_gate),
        G4C=dict(comparisons=g4c, gate=g4c_gate),
        G4D=dict(cells=g4d, gate=g4d_gate),
        G4E=g4e,
        G4F=dict(cells=g4f, gate=g4f_gate),
        G4G=dict(cells=g4g, gate=g4g_gate))
    write_new(os.path.join(HERE, "..", "results",
                           "followup_v4_QA.json" if QA else
                           "followup_v4_2026-12-10.json"), store)
    print("\n=== SCORECARD ===")
    print("G4B:", g4b_gate, json.dumps(g4b))
    print("G4C:", g4c_gate)
    print("G4D:", g4d_gate)
    print("G4E:", json.dumps(g4e))
    print("G4F:", g4f_gate)
    print("G4G:", g4g_gate)
    print("rates:", json.dumps(table, indent=1))


if __name__ == "__main__":
    main()
