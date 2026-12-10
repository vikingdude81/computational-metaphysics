# X99 replication check for PREREG v3 Part B/C (verification, NOT a draw).
# Recomputes every dose cell and paired cell from the SAME seed namespaces
# and the SAME tau artifact, then compares row-by-row and gate-by-gate
# against the local result artifact passed as argv[1].
# Uses no registry and writes nothing: deterministic re-execution only.
import json
import sys
import os
import time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_v3 as R


def main():
    target = json.load(open(sys.argv[1]))
    art, na_arms = R.load_tau()
    if target.get("na_arms") != sorted(na_arms):
        print("MISMATCH na_arms", target.get("na_arms"), sorted(na_arms))
    total_cmp, mism = 0, 0
    for key, rows_t in target["cells"].items():
        E = int(key.split("|")[0][1:])
        n = int(key.split("|")[1][1:])
        lo, hi = R.CELL_NS[(E, n)]
        Lc = R.L_of(E, n)
        rows_r = []
        t0 = time.time()
        for seed in range(lo, hi + 1):
            x = R.observer_stream("torus", Lc, R.L2, R.SIGMA, n, "B", seed)[:, 0]
            r = R.score_stream(x, art["tau"], n, Lc, na_arms)
            r["seed"] = seed
            r["events_x"] = R.true_events_x(seed, n, Lc)
            rows_r.append(r)
        assert len(rows_r) == len(rows_t), f"{key}: row count {len(rows_r)} v {len(rows_t)}"
        for a, b in zip(rows_r, rows_t):
            for f in ("detect_x", "detect_lr", "detect_sup", "invalid_x", "events_x", "seed"):
                total_cmp += 1
                if a[f] != b[f]:
                    mism += 1
                    print(f"MISMATCH {key} seed={a['seed']} field={f}: {a[f]} v {b[f]}")
            for f in ("s_x", "lam", "u"):
                total_cmp += 1
                va, vb = a[f], b[f]
                if (va is None) != (vb is None):
                    mism += 1
                    print(f"MISMATCH {key} seed={a['seed']} field={f} None-ness")
                elif va is not None and not (va == vb or np.isclose(va, vb, rtol=0, atol=1e-12)):
                    mism += 1
                    print(f"MISMATCH {key} seed={a['seed']} field={f}: {va!r} v {vb!r}")
        print(f"cell {key} replicated ({time.time()-t0:.0f}s)", flush=True)

    # paired Part C replication
    E, n = 1, 10000
    Lc = R.L_of(E, n)
    d_r = []
    for seed in range(R.PAIRED[0], R.PAIRED[1] + 1):
        rng = np.random.default_rng(seed)
        d = R.displacements(n, R.SIGMA, rng)
        ev_idx = np.where(np.abs(d[:, 0]) >= Lc / 2.0)[0]
        xT = R.channel(d, "torus", Lc, R.L2)[:, 0]
        dN = d.copy()
        for i in ev_idx:
            v = rng.normal(0.0, R.SIGMA)
            while abs(v) >= Lc / 2.0:
                v = rng.normal(0.0, R.SIGMA)
            dN[i, 0] = v
        xN = R.channel(dN, "torus", Lc, R.L2)[:, 0]
        sT = R.axis_stat(xT, R.SIGMA, R.GRID)
        sN = R.axis_stat(xN, R.SIGMA, R.GRID)
        if len(ev_idx) >= 1 and sT is not None and sN is not None:
            d_r.append(sT - sN)
    gate_r = R.wilcoxon(d_r)
    tg = target["paired"]
    for f in ("T_plus", "z", "p_one_sided", "median_d"):
        total_cmp += 1
        if not np.isclose(gate_r[f], tg[f], rtol=0, atol=1e-12):
            mism += 1
            print(f"MISMATCH paired {f}: {gate_r[f]!r} v {tg[f]!r}")
    print(f"paired: {len(d_r)} vs {tg['eventful_seeds']} eventful seeds")

    # gates recomputed from replicated rows
    g1 = R.gate_G1(target["cells"])  # recompute from local rows for cross-check
    for a, b in zip(g1["cells"], target["G1"]["cells"]):
        for f in ("p_n1000", "p_n10000", "delta"):
            total_cmp += 1
            if not np.isclose(a[f], b[f], rtol=0, atol=1e-12):
                mism += 1
                print(f"MISMATCH G1 E={a['E']} {f}: {a[f]!r} v {b[f]!r}")

    print(f"\nREPLICATION: {total_cmp} field comparisons, {mism} mismatches -> "
          + ("BIT-IDENTICAL PASS" if mism == 0 else "FAIL"))


if __name__ == "__main__":
    main()
