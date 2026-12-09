"""REGISTERED RUN — PREREG v2.1 (docs/PREREG_v2_AMENDMENT.md §7). One draw of seeds 200-219.

REFUSES to start unless results/calibration_tau.json exists (thresholds frozen
before any registered seed [obj 6, 16]). Every artifact carries the protocol
manifest [obj 16]: git SHA, file hashes, dependency versions, tau table used.

Grid (frozen): sigma=2.0 fixed [obj 9 leak removed];
L1 in {1,2,3,4,6,8,12,16,24}; L2=5.0 except H3; n in {1000,10000} (n=100 demoted).
"""
import datetime
import hashlib
import json
import os
import platform
import subprocess
import sys
import numpy as np
import scipy
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env as env_mod
import observers as obs_mod
from env import observer_stream
from observers import (estimate_1d, estimate_2d, detection, axis_stat,
                       signed_compare, max_abs_L, radius_L)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
GRID = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
SIGMA = 2.0
SEEDS = list(range(200, 220))          # registered namespace (v2.1: 100-119 declared
                                       # VOID — partial draw under the replaced
                                       # summed statistic; never written as artifact)
L_GRID = [1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0, 24.0]
# v2.1 direction fix [boundary-map probe, namespace 800000, 2026-12-08]:
# the identifiability boundary is at the FINE end (large L1 relative to sigma:
# wrap events rare -> structure unobservable), NOT the coarse end as v2 stated.
# v2 registered draw was aborted mid-H1 when this was caught; no artifact was
# written and no gate was computed from it (disclosed in PREREG v2.1 section).
OK_CELL = [L for L in L_GRID if SIGMA / L >= 0.15]      # H1 condition cells
FAIL_CELL = [L for L in L_GRID if SIGMA / L < 0.15]     # pre-registered expected-fail probes
NS = [1000, 10000]
REL_TOL = 0.05


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


def manifest():
    try:
        gsha = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"],
                              capture_output=True, text=True).stdout.strip()
    except Exception:
        gsha = "UNKNOWN"
    return dict(git_sha=gsha,
                hashes={"env.py": sha(os.path.join(HERE, "env.py")),
                        "observers.py": sha(os.path.join(HERE, "observers.py")),
                        "run_registered.py": sha(os.path.join(HERE, "run_registered.py"))},
                python=platform.python_version(), numpy=np.__version__, scipy=scipy.__version__,
                grid="exp-linspace(1,32,40)", seeds=SEEDS[:3] + ["..."] + SEEDS[-3:],
                sigma=SIGMA)


def main():
    cal_path = os.path.join(ROOT, "results", "calibration_tau.json")
    if not os.path.exists(cal_path):
        print("REFUSING: calibration_tau.json missing — freeze thresholds first "
              "(run run_calibration.py before touching registered seeds).")
        return 2
    cal = json.load(open(cal_path))
    tau = cal["tau"]
    T = lambda cls, n: tau[f"{cls}|{n}|{SIGMA}"]
    rows, h3_rows, h4 = [], [], {}

    # ---- H1 / H2 recovery+detection grid -------------------------------------
    for L1 in L_GRID:
        for n in NS:
            bx, by, cx = [], [], []
            detB = detC = invB = detBx = detCx = 0
            for s in SEEDS:
                b = observer_stream("torus", L1, 5.0, SIGMA, n, "B", s)
                Lx, Ly, _, _ = estimate_2d(b, SIGMA, GRID)
                if Lx is None or Ly is None:
                    invB += 1
                else:
                    bx.append(abs(Lx - L1) / L1)
                    by.append(abs(Ly - 5.0) / 5.0)
                sb, stB = detection(b, SIGMA, GRID, T("B", n))
                detB += stB == "DETECT"
                invB += stB == "INVALID_FIT"
                # v2.1: explicit x-axis detection (stream-max statistic can be
                # carried by the strongly-wrapped y axis; the L1 claim needs
                # its own axis counted, conservatively vs stream tau)
                detBx += (axis_stat(b[:, 0], SIGMA, GRID) or -9) >= T("B", n)
                c = observer_stream("torus", L1, 5.0, SIGMA, n, "C", s)
                Lcx, _ = estimate_1d(c[:, 0], SIGMA, GRID)
                if Lcx is not None:
                    cx.append(abs(Lcx - L1) / L1)
                sc, stC = detection(c, SIGMA, GRID, T("C", n))
                detC += stC == "DETECT"
                detCx += (axis_stat(c[:, 0], SIGMA, GRID) or -9) >= T("C", n)
            r = dict(L1=L1, n=n, sigma_over_L=SIGMA / L1,
                     B_errx=float(np.median(bx)) if bx else None,
                     B_erry=float(np.median(by)) if by else None,
                     C_errx=float(np.median(cx)) if cx else None,
                     B_det=detB, C_det=detC, B_detx=detBx, C_detx=detCx,
                     invalid=invB,
                     tauB=T("B", n), tauC=T("C", n))
            rows.append(r)
            print(f"H1 L1={L1:<5} n={n:<6} Bx={r['B_errx']} By={r['B_erry']} "
                  f"Cx={r['C_errx']} detB={detB}/20 detBx={detBx}/20 detC={detC}/20")

    # ---- H2 spurious y-id invariance [obj 11] ---------------------------------
    L2s = [2.0, 3.0, 4.0, 6.0, 8.0, 12.0, 16.0]
    yhat = {L2: [GRID[int(np.argmax(estimate_1d(
        observer_stream("torus", 4.0, L2, SIGMA, 1000, "C", s)[:, 0],
        SIGMA, GRID)[1]))] for s in SEEDS] for L2 in L2s}
    ks = {(a, b): float(stats.ks_2samp(yhat[a], yhat[b]).pvalue)
          for i, a in enumerate(L2s) for b in L2s[i + 1:]}
    h4["H2_yid_all_ks_ge_005"] = all(p >= 0.05 for p in ks.values())
    h4["H2_min_ks"] = min(ks.values())

    # ---- H3 equivalence (exact + independent-seed KS + sensitivity) -----------
    exact = all(np.array_equal(
        observer_stream("torus", 4.0, 3.0, SIGMA, nmax, "C", s),
        observer_stream("torus", 4.0, 7.0, SIGMA, nmax, "C", s))
        for nmax in (1000,) for s in SEEDS)
    ks_c = [float(stats.ks_2samp(
        observer_stream("torus", 4.0, 3.0, SIGMA, 1000, "C", s)[:, 0],
        observer_stream("torus", 4.0, 7.0, SIGMA, 1000, "C", s + 1000)[:, 0]).pvalue)
        for s in SEEDS]
    sens = [float(stats.ks_2samp(
        observer_stream("torus", 3.0, 5.0, SIGMA, 1000, "C", s)[:, 0],
        observer_stream("torus", 7.0, 5.0, SIGMA, 1000, "C", s + 1000)[:, 0]).pvalue)
        for s in SEEDS]
    sep = []
    for s in SEEDS:
        ya = observer_stream("torus", 4.0, 3.0, SIGMA, 1000, "B", s)[:, 1]
        yb = observer_stream("torus", 4.0, 7.0, SIGMA, 1000, "B", s + 1000)[:, 1]
        ca, cb = signed_compare(ya, 3.0, 7.0, SIGMA), signed_compare(yb, 3.0, 7.0, SIGMA)
        sep.append(dict(a=ca["d_ab"] if np.isfinite(ca["d_ab"]) else "DECISIVE",
                        b=cb["d_ba"] if np.isfinite(cb["d_ba"]) else "DECISIVE",
                        dec=ca["decisive"] or cb["decisive"]))
    n_pass_b = sum((isinstance(r["a"], float) and r["a"] >= 0.10) or r["a"] == "DECISIVE"
                   for r in sep)
    n_pass_c = sum((isinstance(r["b"], float) and r["b"] >= 0.10) or r["b"] == "DECISIVE"
                   for r in sep)
    h3 = dict(exact_equal_C=exact,
              C_ks_ge005=sum(p >= 0.05 for p in ks_c), C_ks_min=min(ks_c),
              sens_reject=sum(p < 0.05 for p in sens),
              B_sep_a_pass=n_pass_b, B_sep_b_pass=n_pass_c,
              decisive_pairs=sum(r["dec"] for r in sep))
    print("H3:", h3)

    # ---- H4a plane null / H4b D1-D3 + domain-shadow adversary -----------------
    h4a = {}
    for n in NS:
        fp = iv = 0
        for s in SEEDS:
            st = observer_stream("plane", 4.0, 5.0, SIGMA, n, "B", s)
            _, stt = detection(st, SIGMA, GRID, T("B", n))
            fp += stt == "DETECT"
            iv += stt == "INVALID_FIT"
        h4a[f"B_plane_n{n}"] = dict(false_pos=fp, invalid=iv, tau=T("B", n))
    d1e, rad_d1, rad_d2, d3det, d3rad = [], [], [], 0, []
    for n in NS:
        for s in SEEDS:
            d1 = observer_stream("torus", 4.0, 5.0, SIGMA, n, "D1", s)
            Ldx, _, _, _ = estimate_2d(d1, SIGMA, GRID)
            if n == 1000:
                d1e.append(abs(Ldx - 4) / 4 if Ldx is not None else 1.0)
                rad_d1.append(abs(radius_L(d1) - 4) / 4)
                d2 = observer_stream("torus", 4.0, 5.0, SIGMA, n, "D2", s)
                rad_d2.append(abs(radius_L(d2) - 4) / 4)
                d3 = observer_stream("torus", 4.0, 5.0, SIGMA, n, "D3", s)
                _, stt = detection(d3, SIGMA, GRID, T("D3", n))
                d3det += stt == "DETECT"
                d3rad.append(abs(radius_L(d3) - 4) / 4)  # D3 must NOT recover (L=4 nominal)
    h4["H4a"] = h4a
    h4["H4b"] = dict(D1_axis_err_med=float(np.median(d1e)),
                     radius_on_D1_err_med=float(np.median(rad_d1)),
                     radius_on_D2_err_med=float(np.median(rad_d2)),
                     D3_detects=d3det, D3_radius_err_med=float(np.median(d3rad)))
    print("H4:", h4)

    # ---- control cells (no gate) ---------------------------------------------
    ctrl = []
    for kind in ("wrapped_matched", "bounded_uniform", "trunc_gauss"):
        m_err, ma_err, det = [], [], 0
        for s in SEEDS:
            st = observer_stream(kind, 4.0, 5.0, SIGMA, 1000, "B", s)
            mle, _ = estimate_1d(st[:, 0], SIGMA, GRID)
            if mle is not None:
                m_err.append(abs(mle - 4) / 4)
            ma_err.append(abs(max_abs_L(st[:, 0]) - 4) / 4)
            _, stt = detection(st, SIGMA, GRID, T("B", 1000))
            det += stt == "DETECT"
        ctrl.append(dict(kind=kind, lattice_detects=det,
                         mle_err_med=float(np.median(m_err)) if m_err else None,
                         maxabs_err_med=float(np.median(ma_err))))
    print("CTRL:", ctrl)

    out = dict(label="REGISTERED-PREREG-v2.1", drawn="ONCE — seeds 200-219 (100-119 VOID, see PREREG v2.1)",
               generated=datetime.datetime.now().isoformat(timespec="seconds"),
               manifest=manifest(), calibration_sha=sha(cal_path),
               h1_h2_grid=rows, h3=h3, h4=h4, controls=ctrl)
    path = os.path.join(ROOT, "results", f"registered_{datetime.date.today().isoformat()}.json")
    def _json_default(o):
        import numpy as _np
        if isinstance(o, _np.integer):
            return int(o)
        if isinstance(o, _np.floating):
            return float(o)
        if isinstance(o, _np.bool_):
            return bool(o)
        return str(o)
    with open(path, "w") as f:
        json.dump(out, f, indent=1, default=_json_default)
    print(f"\nwrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
