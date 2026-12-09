"""Observer-side estimator: periodized-Gaussian maximum likelihood over candidate
identification periods, INCLUDING the channel's fundamental domain in the model.

Model for "environment identifies with period L": observations are drawn from
    p_L(x) = [ sum_{|m|<=K} N(x - m*L ; sigma) ] * 1[ x in [-L/2, L/2) ]
i.e. the covering-space Gaussian folded by the identification, restricted to the
fundamental domain (integrates to 1). A candidate lattice whose domain excludes
any observed point is rejected outright. This is what prevents the estimator
from inventing a fit: a dense (small-period) lattice is only credible if NO
observation ever exceeds its domain, and a sparse (large-period) lattice is
penalized when the data show fold-bumps it cannot produce.

PREREG v1 section 3, two-stage estimator:
  stage 1: coarse grid argmax; stage 2: local refinement (+-1 grid step, 200 steps).
"""
import numpy as np

NEG_INF = float("-inf")


def axis_loglik(x, L, sigma):
    """Total log-likelihood of 1-D stream x under identification period L
    (periodized Gaussian restricted to the fundamental domain; sigma known)."""
    half = L / 2.0
    if np.any(np.abs(x) >= half):
        return NEG_INF  # domain violation: this identification is impossible
    K = int(np.ceil(4.0 * sigma / L)) + 1
    shifts = np.arange(-K, K + 1) * L
    q = -0.5 * ((x[:, None] - shifts[None, :]) / sigma) ** 2
    m = q.max(axis=1)
    s = np.exp(q - m[:, None]).sum(axis=1)
    return float(np.sum(np.log(s) + m) - len(x) * np.log(sigma * np.sqrt(2 * np.pi)))


def estimate_1d(x, sigma, grid):
    """Return (L_hat, coarse-grid ll surface). Two-stage: coarse + local refinement."""
    ll = np.array([axis_loglik(x, L, sigma) for L in grid])
    i = int(np.argmax(ll))
    lo = grid[max(i - 1, 0)]
    hi = grid[min(i + 1, len(grid) - 1)]
    fine = np.linspace(lo, hi, 200)
    llf = np.array([axis_loglik(x, L, sigma) for L in fine])
    j = int(np.argmax(llf))
    return float(fine[j]), ll


def estimate_2d(stream, sigma, grid):
    Lx, llx = estimate_1d(stream[:, 0], sigma, grid)
    Ly, lly = estimate_1d(stream[:, 1], sigma, grid)
    return Lx, Ly, llx, lly


def axis_ll_surface(x, sigma, grid):
    return np.array([axis_loglik(x, L, sigma) for L in grid])


def detection(stream, sigma, grid, threshold=0.10):
    """Pre-registered detection rule: s >= threshold nats/sample,
    s = [max finite ll over G∩[1,16] - ll(L_max)] / n, axes summed."""
    n = len(stream)
    cols = [stream[:, 0]] if stream.shape[1] == 1 else [stream[:, 0], stream[:, 1]]
    s = 0.0
    small = grid <= grid[-1] / 2
    for c in cols:
        ll = axis_ll_surface(c, sigma, grid)
        cand = ll[small & np.isfinite(ll)]
        if cand.size == 0 or not np.isfinite(ll[-1]):
            continue
        s += cand.max() - ll[-1]
    s /= n
    return s, s >= threshold
