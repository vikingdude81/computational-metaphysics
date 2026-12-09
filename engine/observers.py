"""Observer-side estimators and decision rules — ENGINE v2.

Model for "environment identifies with period L": observations are drawn from
    p_L(x) = [ sum_{|m|<=K} N(x - m*L ; sigma) ] * 1[ x in [-L/2, L/2) ]
i.e. the covering-space Gaussian folded by the identification, restricted to the
fundamental domain (integrates to 1). A candidate lattice whose domain excludes
any observed point is rejected outright (DOMAIN_VIOLATION) — this domain shadow
is part of the model and is studied, not hidden [review obj 8].

v2 decision architecture [obj 4, 5]:
  * Statistical detection: s = [max valid lattice-model ll - ll_unwrapped_null]/n,
    compared against a NULL-CALIBRATED threshold tau_{I,n,sigma} from
    run_calibration.py (>=1000 null replicates; NOT the fixed 0.10).
  * Substantive separation: s >= 0.10 nats/sample kept only as an effect-size
    criterion, reported alongside, never conflated with the statistical test.
  * Denominator is the TRUE unwrapped-Gaussian log-likelihood (no-structure
    reference), not the ll of the largest grid period [obj 5].
  * No silent skips: zero valid candidates => status INVALID_FIT, counted and
    reported; it never passes as a null [obj 5].
"""
import numpy as np

NEG_INF = float("-inf")


def axis_loglik(x, L, sigma):
    """Total log-likelihood of 1-D stream x under identification period L
    (periodized Gaussian restricted to the fundamental domain; sigma known).
    DOMAIN_VIOLATION (any |x| >= L/2) => -inf: that identification is
    impossible for this model."""
    half = L / 2.0
    if np.any(np.abs(x) >= half):
        return NEG_INF
    K = int(np.ceil(4.0 * sigma / L)) + 1
    shifts = np.arange(-K, K + 1) * L
    q = -0.5 * ((x[:, None] - shifts[None, :]) / sigma) ** 2
    m = q.max(axis=1)
    s = np.exp(q - m[:, None]).sum(axis=1)
    return float(np.sum(np.log(s) + m) - len(x) * np.log(sigma * np.sqrt(2 * np.pi)))


def unwrapped_loglik(x, sigma):
    """True no-structure reference: i.i.d. N(0, sigma) on the whole line [obj 5]."""
    x = np.asarray(x, dtype=float)
    return float(-0.5 * np.sum((x / sigma) ** 2)
                 - len(x) * np.log(sigma * np.sqrt(2 * np.pi)))


def axis_ll_surface(x, sigma, grid):
    return np.array([axis_loglik(x, L, sigma) for L in grid])


def estimate_1d(x, sigma, grid):
    """Two-stage estimator (coarse argmax + +-1-step refinement, 200 fine steps).
    Returns (L_hat or None, ll surface). If every candidate is DOMAIN_VIOLATION,
    returns (None, surface) — an all-invalid argmax is meaningless [obj 16]."""
    ll = axis_ll_surface(x, sigma, grid)
    if not np.isfinite(ll).any():
        return None, ll
    i = int(np.argmax(ll))
    lo = grid[max(i - 1, 0)]
    hi = grid[min(i + 1, len(grid) - 1)]
    fine = np.linspace(lo, hi, 200)
    llf = np.array([axis_loglik(x, L, sigma) for L in fine])
    if not np.isfinite(llf).any():
        return float(grid[i]), ll
    return float(fine[int(np.argmax(llf))]), ll


def estimate_2d(stream, sigma, grid):
    Lx, llx = estimate_1d(stream[:, 0], sigma, grid)
    Ly, lly = estimate_1d(stream[:, 1], sigma, grid)
    return Lx, Ly, llx, lly


def detection(stream, sigma, grid, tau):
    """v2 statistical detection.

    s = sum over axes of (max valid lattice-model ll - unwrapped null ll) / n.
    tau: null-calibrated threshold for this (class, n, sigma) stratum.

    Returns (s or None, status):
      status 'DETECT'        s is finite and >= tau
      status 'NO_STRUCTURE'  s is finite and <  tau
      status 'INVALID_FIT'   no valid lattice candidate on any axis -> reported,
                             never a silent null pass [obj 5].
    """
    n = len(stream)
    cols = [stream[:, j] for j in range(stream.shape[1])]
    total = 0.0
    any_valid = False
    for c in cols:
        ll = axis_ll_surface(c, sigma, grid)
        valid = np.isfinite(ll)
        if not valid.any():
            continue
        any_valid = True
        total += ll[valid].max() - unwrapped_loglik(c, sigma)
    if not any_valid:
        return None, "INVALID_FIT"
    s = total / n
    return s, ("DETECT" if s >= tau else "NO_STRUCTURE")


def signed_compare(x, La, Lb, sigma):
    """Signed, bidirectional model comparison [obj 3].

    Returns dict(d_ab, d_ba, decisive): per-sample signed log-likelihood
    differences for hypotheses L_a vs L_b. A DOMAIN_VIOLATION under one model
    while the other is valid is DECISIVE (kept as +/-inf in sign, magnitude
    capped for reporting), never folded into |.| and never replaced by 0.
    """
    la, lb = axis_loglik(x, La, sigma), axis_loglik(x, Lb, sigma)
    n = len(x)
    fa, fb = np.isfinite(la), np.isfinite(lb)
    if fa and fb:
        return dict(d_ab=(la - lb) / n, d_ba=(lb - la) / n, decisive=False)
    if fa and not fb:
        return dict(d_ab=+np.inf, d_ba=-np.inf, decisive=True)
    if fb and not fa:
        return dict(d_ab=-np.inf, d_ba=+np.inf, decisive=True)
    return dict(d_ab=None, d_ba=None, decisive=False, both_invalid=True)


# ---------------- adversarial baselines [obj 7, 8, 9] ----------------

def max_abs_L(x):
    """Support-boundary adversary: L_hat = 2*max|x|. Any domain-restricted model
    is partly fitting this; a lattice claim must beat this baseline to count as
    mechanism identification [obj 8]."""
    return 2.0 * float(np.max(np.abs(x)))


def radius_L(d2_stream):
    """[obj 7] For D2 (or any norm-preserving stream over a square fundamental
    domain of side L): support radius r_max -> L/sqrt(2). Adversary:
    L_hat = sqrt(2)*max||O||. Converges to the true period WITHOUT any wrapping
    mechanism — showing D1's axis failure is estimator/coordinate failure, not
    isolation."""
    r = np.asarray(d2_stream, dtype=float).ravel()
    return float(np.sqrt(2.0) * np.max(r))


def metadata_only_L(sigma, cell_ratio):
    """[obj 9] Leak detector: an agent given sigma and the cell ratio sigma/L
    trivially obtains L = sigma/ratio with ZERO observations. Registered grids
    must not expose sigma/L ratios as known metadata to observers."""
    return sigma / cell_ratio


def oracle_fit(true_L1, true_L2):
    """A1 oracle class: identification received as metadata, not inferred."""
    return float(true_L1), float(true_L2)
