"""ENGINE SELFTEST v2 — validates machinery only. NEVER report as an experimental finding.

Checks (respond to review objections; see docs/PREREG_v2_AMENDMENT.md):
 1. H1: B recovers both torus axes within 5% (n=1000, sigma=2, L=4)
 2. H2 [obj 11]: C recovers x; C's spurious y-identification distribution is
    INVARIANT to the true L2 (well-defined version of 'uncorrelated')
 3. H3a [obj 2]: (i) deterministic array equality of C x-streams for
    torus(L1,3) vs torus(L1,7); (ii) KS non-rejection on INDEPENDENT seeds;
    (iii) positive-sensitivity arm: KS rejects for genuinely different L1
 4. H3b [obj 3]: SIGNED bidirectional separation for B's y-stream at sigma=2
 5. H4a: plane B false-positive count under null-calibrated tau (or placeholder)
 6. H4b [obj 7]: D1 axis-estimator fails; radius adversary RECOVERS L from
    D1/D2 streams (domain shadow); D3 is undetected (true isolation)
 7. [obj 8] wrapped_matched control IS lattice-detected (density vs mechanism),
    with the max-abs support adversary reported alongside
 8. [obj 5] INVALID_FIT status produced (never a silent null pass)
"""
import json
import os
import sys
import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env import observer_stream
from observers import (estimate_1d, estimate_2d, detection, signed_compare,
                       max_abs_L, radius_L)

GRID = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
SEEDS = range(10)          # selftest namespace; pilot was 0-4; registered 100-119;
CAL_NS = 900000            # calibration namespace
HERE = os.path.dirname(os.path.abspath(__file__))


def load_tau(oclass, n, sigma):
    """Null-calibrated tau if the calibration table exists; else placeholder."""
    p = os.path.join(HERE, "..", "results", "calibration_tau.json")
    if os.path.exists(p):
        tab = json.load(open(p))
        key = f"{oclass}|{n}|{sigma}"
        if key in tab["tau"]:
            return tab["tau"][key]
    return 0.10  # EXPLORATORY placeholder until run_calibration.py has run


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
                         np.median(errs) <= 0.05, f"median rel-err={np.median(errs):.3f}"))

    # 2. H2 machinery [obj 11]: spurious y-id invariant to true L2
    L2s = [2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0]
    yhat = {}
    xerr = []
    for L2 in L2s:
        ys, xs_ = [], []
        for s in SEEDS:
            st = observer_stream("torus", 4.0, L2, 2.0, 1000, "C", s)
            Lx, llx = estimate_1d(st[:, 0], 2.0, GRID)
            xs_.append(abs(Lx - 4) / 4)
            ys.append(GRID[int(np.argmax(llx))])
        yhat[L2] = ys
        xerr += xs_
    ks_ok = all(stats.ks_2samp(yhat[a], yhat[b]).pvalue >= 0.05
                for a in L2s for b in L2s if a < b)
    results.append(check("H2 C recovers x (median rel-err<=5%)",
                         np.median(xerr) <= 0.05, f"median rel-err={np.median(xerr):.3f}"))
    results.append(check("H2 C spurious y-id INVARIANT to true L2 (all pairwise KS p>=0.05)",
                         ks_ok))

    # 3. H3 machinery [obj 2]
    # (i) deterministic array equality (same seed => bit-identical x-streams)
    exact = all(
        np.array_equal(observer_stream("torus", 4.0, 3.0, 2.0, 1000, "C", s),
                       observer_stream("torus", 4.0, 7.0, 2.0, 1000, "C", s))
        for s in SEEDS)
    # (ii) independent-seed KS
    ks_ps = [stats.ks_2samp(observer_stream("torus", 4.0, 3.0, 2.0, 1000, "C", s)[:, 0],
                            observer_stream("torus", 4.0, 7.0, 2.0, 1000, "C", s + 500)[:, 0]).pvalue
             for s in SEEDS]
    frac_equiv = np.mean([p >= 0.05 for p in ks_ps])
    # (iii) positive sensitivity: different L1 -> KS must reject
    sens = [stats.ks_2samp(observer_stream("torus", 3.0, 4.0, 2.0, 1000, "C", s)[:, 0],
                           observer_stream("torus", 7.0, 4.0, 2.0, 1000, "C", s + 500)[:, 0]).pvalue
            for s in SEEDS]
    frac_sens = np.mean([p < 0.05 for p in sens])
    results.append(check("H3a C equivalence: exact arrays + indep-seed KS p>=0.05 >=80%",
                         exact and frac_equiv >= 0.8,
                         f"exact={exact} frac={frac_equiv:.1f}"))
    results.append(check("H3a positive sensitivity (different L1 rejected in >=8/10)",
                         frac_sens >= 0.8, f"frac={frac_sens:.1f}"))

    # 4. H3b signed bidirectional [obj 3], sigma=2 (population KL ~0.596 nats)
    d_a, d_b, dec = [], [], 0
    for s in SEEDS:
        ya = observer_stream("torus", 4.0, 3.0, 2.0, 1000, "B", s)[:, 1]
        yb = observer_stream("torus", 4.0, 7.0, 2.0, 1000, "B", s + 500)[:, 1]
        ca = signed_compare(ya, 3.0, 7.0, 2.0)   # data from L2=3 world
        cb = signed_compare(yb, 3.0, 7.0, 2.0)   # data from L2=7 world
        dec += ca["decisive"] + cb["decisive"]
        d_a.append(ca["d_ab"] if np.isfinite(ca["d_ab"]) else np.inf)
        d_b.append(cb["d_ba"] if np.isfinite(cb["d_ba"]) else np.inf)
    med_a = np.median([v for v in d_a if np.isfinite(v)]) if any(np.isfinite(v) for v in d_a) else np.inf
    med_b = np.median([v for v in d_b if np.isfinite(v)]) if any(np.isfinite(v) for v in d_b) else np.inf
    results.append(check("H3b B SIGNED separation both directions (median >=0.10 or decisive)",
                         (med_a >= 0.10 or np.isinf(med_a)) and (med_b >= 0.10 or np.isinf(med_b)),
                         f"med_a={med_a:.3f} med_b={med_b:.3f} decisive={dec}/20"))

    # 5. H4a plane false positives under calibrated tau_B.
    #    Gate = 95th pct of Binom(10, 0.05) = 2: a CORRECTLY calibrated 5% test
    #    is expected to false-fire ~0.5/10; gating at <=1 would fail 8.6% of the
    #    time even with correct machinery (verified: probe_null_qa.py FP 5-7/100).
    tau_b = load_tau("B", 1000, 2.0)
    fp, invalid = 0, 0
    for s in SEEDS:
        st = observer_stream("plane", 4.0, 4.0, 2.0, 1000, "B", s)
        _, status = detection(st, 2.0, GRID, tau_b)
        fp += status == "DETECT"
        invalid += status == "INVALID_FIT"
    results.append(check(f"H4a plane B false positives (tau={tau_b:.3f})", fp <= 2,
                         f"{fp}/10 (invalid={invalid})"))

    # 6. H4b [obj 7]: D1 axis failure vs radius recovery; D3 true isolation
    d1_err, rad_err = [], []
    for s in SEEDS:
        d1 = observer_stream("torus", 4.0, 4.0, 2.0, 1000, "D1", s)
        Ldx, _, _, _ = estimate_2d(d1, 2.0, GRID)
        d1_err.append(abs(Ldx - 4) / 4 if Ldx is not None else 1.0)
        d2 = observer_stream("torus", 4.0, 4.0, 2.0, 1000, "D2", s)
        rad_err.append(abs(radius_L(d2) - 4) / 4)
    tau_d3 = load_tau("D3", 1000, 2.0)
    d3_detected = 0
    for s in SEEDS:
        d3 = observer_stream("torus", 4.0, 4.0, 2.0, 1000, "D3", s)
        _, status = detection(d3, 2.0, GRID, tau_d3)
        d3_detected += status == "DETECT"
    results.append(check("H4b D1 axis-estimator fails (median rel-err >=20%)",
                         np.median(d1_err) >= 0.20, f"median D1 rel-err={np.median(d1_err):.2f}"))
    results.append(check("H4b radius adversary RECOVERS L from D2 (median rel-err <=10%) [domain shadow]",
                         np.median(rad_err) <= 0.10, f"median radius rel-err={np.median(rad_err):.3f}"))
    #    D3 gate = Binom(10,0.05) 95th pct = 2 (same reasoning as H4a): a
    #    correctly calibrated test false-fires 5% per draw by construction.
    results.append(check("H4b D3 genuinely isolated: detections <=2/10 (Binom 95pct)",
                         d3_detected <= 2, f"{d3_detected}/10"))

    # 7. [obj 8] matched-density control detected by lattice model; max-abs baseline
    tau_b2 = load_tau("B", 1000, 2.0)
    wm_detected, wm_s, ma_err, mle_err = 0, [], [], []
    for s in SEEDS:
        wm = observer_stream("wrapped_matched", 4.0, 4.0, 2.0, 1000, "B", s)
        _, status = detection(wm, 2.0, GRID, tau_b2)
        wm_detected += status == "DETECT"
        mle, _ = estimate_1d(wm[:, 0], 2.0, GRID)
        if mle is not None:
            mle_err.append(abs(mle - 4) / 4)
        ma_err.append(abs(max_abs_L(wm[:, 0]) - 4) / 4)
    results.append(check("CTRL wrapped_matched IS lattice-detected (density=/= mechanism)",
                         wm_detected >= 8, f"{wm_detected}/10; "
                         f"MLE rel-err={np.median(mle_err):.3f} vs max-abs={np.median(ma_err):.3f}"))

    # 8. [obj 5] INVALID_FIT path
    st = observer_stream("plane", 4.0, 4.0, 20.0, 500, "B", 0)  # sigma >> grid max/2
    _, status = detection(st, 20.0, GRID, 0.10)
    results.append(check("INVALID_FIT status emitted when all candidates violate domain",
                         status == "INVALID_FIT", f"status={status}"))

    n_ok = sum(results)
    print(f"\nSELFTEST v2: {n_ok}/{len(results)} checks passed "
          f"({'machinery OK' if n_ok == len(results) else 'FIX ENGINE BEFORE ANY RUN'})")
    return 0 if n_ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
