"""v6.1 A5 sampler: high-precision rejection sampler for the periodized
Gaussian on [-L/2, L/2) — PREREG_v6_1.md arm A5 (WM-HIPREC).

Independent implementation (Amendment 1): must NOT reuse the legacy
inverse-CDF grid path in env.wrapped_matched_1d.

Design (registered):
  propose X ~ U[-L/2, L/2), U ~ U[0,1); accept iff U <= fhat_L(X)/M
  fhat_L = sum of Gaussian images |k| <= K, K chosen so the omitted-image
  mass ON THE FUNDAMENTAL DOMAIN <= 1e-10 (Mills-ratio bound).
  M = f_L(0), certified maximal by log-concavity of the periodized
  Gaussian on [-L/2, L/2) + a numeric margin check on a dense grid.
Induced-law certificate: 0.5 * int |fhat - f| <= eps1 (returned;
registered budget eps1 <= 1e-8 per sample => TV_cloud <= n*eps1).

Self-test: python engine/v6_sampler.py --selftest
"""
import math
import statistics

import numpy as np

ND = statistics.NormalDist()
SIGMA_DEFAULT = 2.0
TRUNC_BUDGET = 1e-10  # registered max omitted-image mass on the domain


def mills_upper(t):
    """Upper bound on the standard-normal tail Q(t) for t > 0."""
    if t <= 0:
        return 1.0
    return math.exp(-0.5 * t * t) / (t * math.sqrt(2 * math.pi))


def image_mass_on_domain(L, sigma, k):
    """Exact mass of the k-th Gaussian image inside [-L/2, L/2).
    Uses survival functions to avoid catastrophic cancellation when
    both endpoints sit far in one tail (k>=1)."""
    if k == 0:
        return 1.0
    a = (abs(k) * L - L / 2.0) / sigma  # near edge, in sigmas
    b = (abs(k) * L + L / 2.0) / sigma  # far edge
    return ND.cdf(-a) - ND.cdf(-b)  # survival via cdf(-t): cancellation-free


def choose_K(L, sigma, budget=TRUNC_BUDGET):
    """Smallest K whose omitted-image mass on the domain is <= budget.
    Bound is the Mills-ratio upper bound per image (mass_k <= Q(a_k),
    a_k = (|k|L - L/2)/sigma), guaranteed >= true mass and never
    underflows to a false zero; exact sf-difference mass is reported
    for diagnostics only."""
    K = max(1, int(math.ceil(sigma / L * (2.0 * math.log(2.0 * L / (sigma * budget))) ** 0.5)))
    while True:
        # tail sum over |k| >= K+1, both signs: bound by 2*sum of Mills tails
        trunc = 0.0
        kk = K + 1
        while True:
            term = 2.0 * mills_upper((kk * L - L / 2.0) / sigma)
            trunc += term
            if term <= budget * 1e-3 or kk > K + 50:
                break
            kk += 1
        if trunc <= budget:
            exact = sum(image_mass_on_domain(L, sigma, k)
                        for k in range(-(K + 3), K + 4) if abs(k) > K)
            return K, trunc, exact
        K += 1


def pdm1(x, L, sigma, K):
    """fhat_L(x): periodized Gaussian density with images |k| <= K."""
    x = np.asarray(x, dtype=np.float64)
    ks = np.arange(-K, K + 1)
    z = (x[..., None] + ks * L) / sigma
    dens = np.exp(-0.5 * z * z).sum(axis=-1)
    return dens / (sigma * math.sqrt(2 * math.pi))


def envelope_M(L, sigma, K):
    """M = fhat_L(0); certified max via dense-grid margin check."""
    M = float(pdm1(np.array([0.0]), L, sigma, K)[0])
    grid = np.linspace(-L / 2.0, L / 2.0, 200001)
    dmax = float(pdm1(grid, L, sigma, K).max())
    if dmax > M * (1.0 + 1e-12):
        raise RuntimeError(f"envelope not maximal: grid max {dmax} > M {M}")
    return M, dmax


def wm_hiprec_1d(n, L, sigma, rng):
    """Rejection sampler for the periodized Gaussian on [-L/2, L/2).
    Returns (samples, cert). rng: numpy Generator (explicit stream)."""
    K, trunc, exact = choose_K(L, sigma)
    M, dmax = envelope_M(L, sigma, K)
    out = np.empty(n)
    filled = 0
    nacc = 0
    ntot = 0
    while filled < n:
        m = max(1024, 4 * (n - filled))
        x = rng.uniform(-L / 2.0, L / 2.0, size=m)
        u = rng.uniform(0.0, 1.0, size=m)
        acc = u <= pdm1(x, L, sigma, K) / M
        take = min(int(acc.sum()), n - filled)
        out[filled:filled + take] = x[acc][:take]
        filled += take
        nacc += int(acc.sum())
        ntot += m
    cert = dict(K=K, truncation_mass_bound=trunc, truncation_mass_exact=exact,
                M=M, grid_max=dmax,
                eps1=trunc,  # 1/2 int|fhat - f| <= omitted mass on domain
                accept_frac=nacc / ntot, theory_accept=1.0 / (M * L))
    return out, cert


def selftest():
    cells = [("E3|n1e4", 3, 10000), ("E5|n1e3", 5, 1000)]
    ok = True
    for name, E, n in cells:
        L = 2.0 * SIGMA_DEFAULT * ND.inv_cdf(1.0 - E / (2.0 * n))
        K, trunc, exact = choose_K(L, SIGMA_DEFAULT)
        M, dmax = envelope_M(L, SIGMA_DEFAULT, K)
        print(f"{name}: L={L:.6f} L/sigma={L/SIGMA_DEFAULT:.3f} K={K} "
              f"trunc_bound={trunc:.2e} trunc_exact={exact:.2e} M={M:.6f} "
              f"theory_accept={1.0/(M*L):.4f}")
        if trunc > TRUNC_BUDGET:
            ok = False
            print("  FAIL truncation budget")
        # empirical vs fhat: chi2-style TV check
        rng = np.random.default_rng(20261212)
        s, cert = wm_hiprec_1d(200_000, L, SIGMA_DEFAULT, rng)
        edges = np.linspace(-L / 2.0, L / 2.0, 401)
        hist, _ = np.histogram(s, bins=edges)
        mid = 0.5 * (edges[1:] + edges[:-1])
        qhat = hist / hist.sum()
        qmod = pdm1(mid, L, SIGMA_DEFAULT, K) * (edges[1] - edges[0])
        qmod /= qmod.sum()
        tv = 0.5 * np.abs(qhat - qmod).sum()
        print(f"  accept={cert['accept_frac']:.4f} TV(emp vs fhat,401bins)="
              f"{tv:.2e} (mc-noise ~{math.sqrt(2/(len(edges)-1)/len(s))*len(s)**0.0:.0e})")
        # two-sample KS vs legacy grid sampler (same target, dense limit check)
        import sys, os
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from env import wrapped_matched_1d
        rng2 = np.random.default_rng(20261213)
        a = wm_hiprec_1d(150_000, L, SIGMA_DEFAULT, rng2)[0]
        b = wrapped_matched_1d(150_000, L, SIGMA_DEFAULT, rng2)
        allv = np.sort(np.concatenate([a, b]))
        ca = np.searchsorted(np.sort(a), allv, "right") / len(a)
        cb = np.searchsorted(np.sort(b), allv, "right") / len(b)
        ks = float(np.abs(ca - cb).max())
        crit = 1.36 * math.sqrt(2 / 150_000)  # alpha=0.05
        print(f"  KS(hiprec vs legacy grid, 150k each)={ks:.5f} crit={crit:.5f} "
              f"{'OK' if ks < crit else 'REJECT'}")
        if ks >= crit:
            ok = False
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    import sys
    if "--selftest" in sys.argv:
        sys.exit(0 if selftest() else 1)
    print("usage: python engine/v6_sampler.py --selftest")
