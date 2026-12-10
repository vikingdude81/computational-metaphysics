# X99 replication check for PREREG v4 dose draw (verification, NOT a draw).
# Recomputes every dose cell from the SAME seed namespaces and the SAME tau
# artifact, compares row-by-row (atol=1e-12 floats, exact bools) and
# gate-by-gate against the local artifact. argv[1]=followup_v4 artifact,
# argv[2]=tau artifact. No registry, no writes.
import json
import sys
import os
import time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import run_v4 as R


def main():
    target = json.load(open(sys.argv[1]))
    R.TAU_PATH = sys.argv[2]
    with open(sys.argv[2]) as f:
        if json.load(f)["label"].endswith("-QA"):
            R.QA = True  # QA smoke replication (relaxed label/VAL asserts)
    art = R.load_tau()
    tau = art["tau"]
    models = {k: R.Logistic(np.array(m["mu"]), np.array(m["sd"]),
                            np.array(m["w"]), m["b"])
              for k, m in art["o7_models"].items()}
    total_cmp, mism = 0, 0
    rows_by_cell = {}
    FLOAT_FIELDS = ("u", "s2", "s3", "s4", "s5", "lam", "p7", "L")
    BOOL_FIELDS = tuple(f"d_{a}" for a in R.ARMS)
    EXACT_FIELDS = ("seed", "events_x", "E", "n")
    for key, rows_t in target["cells"].items():
        E = int(key.split("|")[0][1:])
        n = int(key.split("|")[1][1:])
        lo = rows_t[0]["seed"]
        hi = lo + len(rows_t) - 1
        Lc = R.L_of(E, n)
        rows_r = []
        t0 = time.time()
        for seed in range(lo, hi + 1):
            x = R.torus_stream(n, Lc, seed)
            b = R.base_stats(x, seed)
            lam, _ = R.per_L_stats(x, Lc)
            p7 = float(models[key].predict(
                R.o7_features(x, seed, Lc, b)[None, :])[0])
            r = dict(seed=seed, E=E, n=n, L=Lc,
                     events_x=R.true_events_x(seed, n, Lc),
                     u=b["u"], s2=b["s2"], s3=b["s3"], s4=b["s4"],
                     s5=b["s5"], lam=lam, p7=p7)
            for arm in R.ARMS:
                r[f"d_{arm}"] = R.decide(arm, E, n, b, lam, p7, tau)
            rows_r.append(r)
        assert len(rows_r) == len(rows_t), \
            f"{key}: row count {len(rows_r)} v {len(rows_t)}"
        for a, b_ in zip(rows_r, rows_t):
            for f in EXACT_FIELDS + BOOL_FIELDS:
                total_cmp += 1
                if a[f] != b_[f]:
                    mism += 1
                    print(f"MISMATCH {key} seed={a['seed']} field={f}: "
                          f"{a[f]!r} v {b_[f]!r}")
            for f in FLOAT_FIELDS:
                total_cmp += 1
                va, vb = a[f], b_[f]
                if (va is None) != (vb is None):
                    mism += 1
                    print(f"MISMATCH {key} seed={a['seed']} field={f} "
                          f"None-ness")
                elif va is not None and not (
                        va == vb or
                        np.isclose(va, vb, rtol=0, atol=1e-12)):
                    mism += 1
                    print(f"MISMATCH {key} seed={a['seed']} field={f}: "
                          f"{va!r} v {vb!r}")
        rows_by_cell[key] = rows_r
        print(f"cell {key} replicated ({time.time()-t0:.0f}s)", flush=True)

    # gate cross-checks recomputed from replicated rows (rates must match)
    def rate(key, arm):
        return float(np.mean([r[f"d_{arm}"] for r in rows_by_cell[key]]))

    for key, trow in target["rates"].items():
        for arm, tv in trow.items():
            if arm == "invalid_O2":
                continue
            total_cmp += 1
            rv = rate(key, arm)
            if not np.isclose(rv, tv, rtol=0, atol=1e-12):
                mism += 1
                print(f"MISMATCH rate {key} {arm}: {rv!r} v {tv!r}")
    print(f"\nREPLICATION: {total_cmp} field comparisons, {mism} mismatches"
          " -> " + ("NUMERICALLY REPRODUCIBLE PASS (atol=1e-12)"
                    if mism == 0 else "FAIL"))


if __name__ == "__main__":
    main()
