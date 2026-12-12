"""v6.0 diagnostic — WM sampler density-match audit (adversarial review 2026-12-12 §2).

Question: engine/env.py wrapped_matched_1d builds a periodized-Gaussian CDF on a
4001-point uniform grid (trapezoidal integration) and samples by linear inverse
CDF interpolation. The induced density is piecewise CONSTANT between grid nodes;
the true torus-channel marginal is smooth. Are the v5 G5C rate differences
consistent with this numerical mismatch plus sampling noise?

Diagnostic only: consumes NO confirmatory namespace. Draws are DIAG namespace
(registered). No gates adjudicated here.

Outputs: results/density_match_audit_v6.json
"""
import json
import os
import numpy as np

from v3_common import SIGMA, L_of, reserve, mark_consumed
from env import periodized_cdf_grid

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "results", "density_match_audit_v6.json")

DIAG_NS = 3000000  # fresh diagnostic series; audited against registry 2026-12-12
DIAG_SPAN = 1000   # per draw group

CELLS = [(3, 10000), (5, 1000)]          # the two hot cells from G5C
LADDER = [4001, 16001, 64001]
NQ = 400001                               # quadrature grid for true density
N_EMP = 250000                            # samples per arm for empirical audit


def true_periodized_density(x, L, sigma):
    K = int(np.ceil(6.0 * sigma / L)) + 2
    shifts = np.arange(-K, K + 1) * L
    q = -0.5 * ((x[:, None] - shifts[None, :]) / sigma) ** 2
    m = q.max(axis=1)
    d = np.exp(q - m[:, None]).sum(axis=1) * np.exp(m)
    return d / (sigma * np.sqrt(2.0 * np.pi))


def analytic_audit(E, n, npts):
    """TV and squared Hellinger between true periodized Gaussian and the
    piecewise-constant density induced by the grid sampler."""
    L = L_of(E, n)
    xs, cdf = periodized_cdf_grid(L, SIGMA, npts=npts)
    step = xs[1] - xs[0]
    xq = np.linspace(-L / 2.0, L / 2.0, NQ)
    ftrue = true_periodized_density(xq, L, SIGMA)
    idx = np.clip(np.searchsorted(xs, xq, side="right") - 1, 0, npts - 2)
    fsam = np.diff(cdf)[idx] / step
    tv = 0.5 * np.trapezoid(np.abs(ftrue - fsam), xq)
    h2 = 0.5 * np.trapezoid((np.sqrt(ftrue) - np.sqrt(fsam)) ** 2, xq)
    # tensorised bounds on joint TV for n i.i.d. clouds:
    bound_hellinger = float(np.sqrt(max(0.0, 1.0 - (1.0 - h2) ** n)))
    bound_linear = float(min(1.0, n * tv))
    return dict(E=E, n=n, npts=npts, L=L, grid_step=step,
                tv_1=float(tv), h2_1=float(h2),
                tv_n_bound_hellinger=bound_hellinger,
                tv_n_bound_linear=bound_linear)


def empirical_audit(E, n, npts, seed_lo):
    """Two-sample KS + tail audit between the exact wrapped-Gaussian channel
    (normal + mod) and the grid sampler, N_EMP draws per arm."""
    L = L_of(E, n)
    rng_t = np.random.default_rng(seed_lo)
    rng_w = np.random.default_rng(seed_lo + 500)
    xt = rng_t.normal(0.0, SIGMA, size=N_EMP)
    xt = (xt + L / 2.0) % L - L / 2.0
    xs, cdf = periodized_cdf_grid(L, SIGMA, npts=npts)
    xw = np.interp(rng_w.uniform(0.0, 1.0, size=N_EMP), cdf, xs)
    allv = np.sort(np.concatenate([xt, xw]))
    cdf_t = np.searchsorted(np.sort(xt), allv, side="right") / N_EMP
    cdf_w = np.searchsorted(np.sort(xw), allv, side="right") / N_EMP
    ks = float(np.max(np.abs(cdf_t - cdf_w)))
    ks_crit = float(1.36 * np.sqrt(2.0 / N_EMP))  # alpha=0.01 two-sample
    edge = 0.49 * L
    tail_t = int(np.sum(np.abs(xt) >= edge))
    tail_w = int(np.sum(np.abs(xw) >= edge))
    mx_t, mx_w = float(np.max(np.abs(xt))), float(np.max(np.abs(xw)))
    return dict(E=E, n=n, npts=npts, seed_lo=seed_lo, N=N_EMP,
                ks=ks, ks_crit_01=ks_crit, ks_rejects=bool(ks > ks_crit),
                tail_edge=edge, tail_torus=tail_t, tail_wm=tail_w,
                maxabs_torus=mx_t, maxabs_wm=mx_w)


def main():
    out = dict(kind="DIAGNOSTIC density-match audit (no gates)",
               created="2026-12-12", cells=CELLS, ladder=LADDER,
               nq=NQ, n_emp=N_EMP, analytic=[], empirical=[])
    # analytic ladder: no draws, no registry entries
    for (E, n) in CELLS:
        for npts in LADDER:
            out["analytic"].append(analytic_audit(E, n, npts))
    # empirical ladder: registered DIAG draws
    lo = DIAG_NS
    for (E, n) in CELLS:
        for npts in LADDER:
            name = f"v6-diag densmatch E{E} n{n} npts{npts}"
            reserve(name, lo, lo + DIAG_SPAN - 1)
            out["empirical"].append(empirical_audit(E, n, npts, lo))
            mark_consumed(name)
            lo += DIAG_SPAN
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
    for a in out["analytic"]:
        print(f"ANALYTIC E{a['E']}|n{a['n']} npts={a['npts']}: "
              f"TV1={a['tv_1']:.3e} H2_1={a['h2_1']:.3e} "
              f"TVn<Hell {a['tv_n_bound_hellinger']:.4f} "
              f"/ <lin {a['tv_n_bound_linear']:.4f}")
    for e in out["empirical"]:
        print(f"EMPIRICAL E{e['E']}|n{e['n']} npts={e['npts']}: "
              f"KS={e['ks']:.5f} (crit {e['ks_crit_01']:.5f}) "
              f"reject={e['ks_rejects']} tails {e['tail_torus']}/{e['tail_wm']}")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
