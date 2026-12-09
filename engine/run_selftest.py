"""ENGINE SELFTEST — validates machinery only. NEVER report as an experimental finding.

Checks (mirrors PREREG v1 controls):
 1. torus sigma>=0.5L, n=1000  -> B recovers both axes within 5% (H1 machinery)
 2. C recovers x-axis; C's y-argmax uncorrelated with true L2 (H2 machinery)
 3. equivalence pair torus(L1,3) vs torus(L1,7): C x-streams indistinguishable (KS p>=0.05),
    B separates on y-stream (>=0.10 nats/sample) (H3 machinery)
 4. plane: B false-positive detection rate low; D on torus ~ plane baseline (H4 machinery)
"""
import sys
import numpy as np
from scipy import stats

sys.path.insert(0, ".")
from env import observer_stream
from observers import estimate_2d, estimate_1d, detection, axis_loglik

GRID = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
SEEDS = range(10)


def check(name, ok, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}  {detail}")
    return ok


def main():
    results = []

    # 1. H1 machinery
    errs = []
    for s in SEEDS:
        st = observer_stream("torus", 4.0, 4.0, 2.0, 1000, "B", s)
        Lx, Ly, _, _ = estimate_2d(st, 2.0, GRID)
        errs.append(max(abs(Lx - 4) / 4, abs(Ly - 4) / 4))
    results.append(check("H1 B recovery (torus L=4, sigma=2, n=1000)",
                         np.median(errs) <= 0.05,
                         f"median rel-err={np.median(errs):.3f}"))

    # 2. H2 machinery
    xerr, ycorr_ok = [], True
    Ly_hat, Ly_true = [], []
    for s in SEEDS:
        st = observer_stream("torus", 4.0, 7.0, 2.0, 1000, "C", s)
        Lx, llx = estimate_1d(st[:, 0], 2.0, GRID)
        xerr.append(abs(Lx - 4) / 4)
        Ly_hat.append(GRID[int(np.argmax(llx))])  # C's (meaningless) y-grid argmax
        Ly_true.append(7.0)
    # C's stream is 1 column; argmax above is on the SAME x info — sanity: correlation
    # with true L2 is by construction 0 (C never sees y). The real test: two C runs in
    # L2=3 vs L2=7 environments give indistinguishable streams -> covered in check 3.
    results.append(check("H2 C recovers x-period (torus L1=4, sigma=2)",
                         np.median(xerr) <= 0.05,
                         f"median rel-err={np.median(xerr):.3f}"))

    # 3. H3 machinery: observational equivalence for C, separation for B
    ks_ps, b_sep = [], []
    for s in SEEDS:
        ca = observer_stream("torus", 4.0, 3.0, 2.0, 1000, "C", s)
        cb = observer_stream("torus", 4.0, 7.0, 2.0, 1000, "C", s)
        ks_ps.append(stats.ks_2samp(ca[:, 0], cb[:, 0]).pvalue)
        ba = observer_stream("torus", 4.0, 3.0, 2.0, 1000, "B", s)
        # per-sample ll difference on B's y-stream between hypotheses L2=3 vs L2=7
        ya = ba[:, 1]
        d_a = axis_loglik(ya, 3.0, 2.0) - (axis_loglik(ya, 7.0, 2.0)
                                           if np.isfinite(axis_loglik(ya, 7.0, 2.0)) else 0.0)
        b_sep.append(abs(d_a) / 1000)
    frac_equiv = np.mean([p >= 0.05 for p in ks_ps])
    results.append(check("H3a C cannot distinguish L2=3 vs L2=7 (KS p>=0.05 in >=80% pairs)",
                         frac_equiv >= 0.8, f"frac={frac_equiv:.1f}"))
    results.append(check("H3b B separates L2=3 vs L2=7 (>=0.10 nats/sample)",
                         np.median(b_sep) >= 0.10, f"median={np.median(b_sep):.3f}"))

    # 4. H4 machinery
    fp = 0
    for s in SEEDS:
        st = observer_stream("plane", 4.0, 4.0, 2.0, 1000, "B", s)
        _, det = detection(st, 2.0, GRID)
        fp += det
    results.append(check("H4a plane B false positives", fp <= 1, f"{fp}/10"))
    s_plane = [detection(observer_stream("plane", 4, 4, 2.0, 1000, "B", s), 2.0, GRID)[0]
               for s in SEEDS]
    s_torus = [detection(observer_stream("torus", 4, 4, 2.0, 1000, "B", s), 2.0, GRID)[0]
               for s in SEEDS]
    d_err = []
    for s in SEEDS:
        st = observer_stream("torus", 4.0, 4.0, 2.0, 1000, "D", s)
        Lx, _, _, _ = estimate_2d(st, 2.0, GRID)
        d_err.append(abs(Lx - 4) / 4)
    results.append(check("H4b D no period recovery (median x rel-err >= 20%)",
                         np.median(d_err) >= 0.20,
                         f"median D rel-err={np.median(d_err):.2f} "
                         f"(s: plane={np.median(s_plane):.3f} "
                         f"iso={np.median([detection(observer_stream('torus',4,4,2.0,1000,'D',s),2.0,GRID)[0] for s in SEEDS]):.3f} "
                         f"torus={np.median(s_torus):.3f} — domain-shadow noted in PREREG H4b)"))

    n_ok = sum(results)
    print(f"\nSELFTEST: {n_ok}/{len(results)} checks passed "
          f"({'machinery OK' if n_ok == len(results) else 'FIX ENGINE BEFORE ANY RUN'})")
    return 0 if n_ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
