"""v4 shared machinery: observer battery O1..O7, per-(cell,arm) taus,
plane-null pools, O7 logistic (IRLS). See docs/PREREG_v4.md.

Null = unconditional no-identification plane N(0,sigma) streams at the
cell's n (design-amendment 0: torus zero-event local nulls withdrawn
pre-run — product-measure degenerate + conditional-null error).
"""
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env import observer_stream, displacements
from observers import axis_stat, axis_loglik, unwrapped_loglik
from v3_common import SIGMA, L_of

L2 = 5.0
CELLS = [(E, n) for E in (1, 3, 5, 10) for n in (1000, 10000)]
ARMS = ("O1", "O2", "O3", "O4", "O5", "O6", "O7")
ARMS_CONF = ("O1", "O2", "O3", "O4", "O5", "O6")   # confirmatory tier
HOT = ("E5|n1000", "E3|n10000")                   # pre-registered hot cells

GRID40 = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
GRID400 = np.exp(np.linspace(np.log(1.0), np.log(32.0), 400))
GRIDC = np.exp(np.linspace(np.log(1.0), np.log(64.0), 400))
GRID_NAME40 = "exp-linspace(1,32,40)"
SHIFT_SPACING = np.log(32.0) / 39.0
NEG_INF = float("-inf")


def tau_key(arm, E, n):
    return f"{arm}|E{E}|n{n}"


def shifted_grid(seed):
    delta = np.random.default_rng(seed).uniform(0.0, SHIFT_SPACING)
    return np.exp(np.linspace(0.0, np.log(32.0), 40) + delta)


def o5_stat(x):
    """Continuous-MLE lattice-vs-unwrapped stat, L in [1,64]."""
    ll = np.array([axis_loglik(x, L, SIGMA) for L in GRIDC])
    if not np.isfinite(ll).any():
        return None
    i = int(np.argmax(ll))
    lo, hi = GRIDC[max(i - 1, 0)], GRIDC[min(i + 1, len(GRIDC) - 1)]
    fine = np.linspace(lo, hi, 200)
    llf = np.array([axis_loglik(x, L, SIGMA) for L in fine])
    best = float(ll[i])
    if np.isfinite(llf).any():
        best = max(best, float(llf[int(np.argmax(llf))]))
    return (best - unwrapped_loglik(x, SIGMA)) / len(x)


def base_stats(x, seed):
    """Observer stats independent of cell L (shared across E at fixed n)."""
    n = len(x)
    s40 = axis_stat(x, SIGMA, GRID40)
    s400 = axis_stat(x, SIGMA, GRID400)
    s40s = axis_stat(x, SIGMA, shifted_grid(seed))
    s5 = o5_stat(x)
    u = 2.0 * float(np.max(np.abs(x)))
    return dict(u=u, s2=s40, s3=s400, s4=s40s, s5=s5, s2_raw=s40)


def per_L_stats(x, Lc):
    """Cell-dependent stats: O6 lam and O7 frac feature."""
    la = axis_loglik(x, Lc, SIGMA)
    lam = (la - unwrapped_loglik(x, SIGMA)) / len(x) if np.isfinite(la) else None
    fL = float(np.mean(np.abs(x) >= Lc / 4.0))
    return lam, fL


def o7_features(x, seed, Lc, bstats):
    mx = float(np.max(np.abs(x)))
    return np.array([mx,
                     float(np.mean(x * x)),
                     (bstats["s2_raw"] if bstats["s2_raw"] is not None else 0.0),
                     1.0 if bstats["s2_raw"] is None else 0.0,
                     float(np.mean(np.abs(x) >= 1.0)),
                     float(np.mean(np.abs(x) >= 2.0)),
                     per_L_stats(x, Lc)[1]], dtype=float)


def plane_stream(n, seed):
    return observer_stream("plane", 4.0, 4.0, SIGMA, n, "B", seed)[:, 0]


def torus_stream(n, Lc, seed):
    return observer_stream("torus", Lc, L2, SIGMA, n, "B", seed)[:, 0]


def true_events_x(seed, n, L1):
    rng = np.random.default_rng(seed)
    d = displacements(n, SIGMA, rng)
    return int(np.sum(np.abs(d[:, 0]) >= L1 / 2.0))


# ---------------- O7 logistic (numpy IRLS, L2 = 1e-3, <=50 iters) ----------

class Logistic:
    def __init__(self, mu, sd, w, b):
        self.mu, self.sd, self.w, self.b = mu, sd, w, b

    def predict(self, Z):
        z = (np.asarray(Z, dtype=float) - self.mu) / self.sd
        p = 1.0 / (1.0 + np.exp(-(z @ self.w + self.b)))
        return p


def fit_logistic(Z0, Z1, l2=1e-3, iters=50):
    Z0 = np.asarray(Z0, dtype=float)
    Z1 = np.asarray(Z1, dtype=float)
    mu = Z0.mean(axis=0)
    sd = Z0.std(axis=0)
    sd[sd == 0.0] = 1.0
    X = np.vstack([(Z0 - mu) / sd, (Z1 - mu) / sd])
    y = np.concatenate([np.zeros(len(Z0)), np.ones(len(Z1))])
    X = np.hstack([X, np.ones((len(X), 1))])
    w = np.zeros(X.shape[1])
    reg = l2 * np.eye(X.shape[1])
    reg[-1, -1] = 0.0
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-X @ w))
        W = np.maximum(p * (1 - p), 1e-9)
        g = X.T @ (y - p) - reg @ w
        H = X.T @ (X * W[:, None]) + reg
        step = np.linalg.solve(H, g)
        w = w + step
        if np.max(np.abs(step)) < 1e-8:
            break
    return Logistic(mu, sd, w[:-1], w[-1])


# ---------------- decision rules (single source of truth) ------------------

def decide(arm, E, n, b, lam, p7, tau):
    """b = base_stats dict; returns bool decision for the cell's tau."""
    t = tau[tau_key(arm, E, n)]
    if arm == "O1":
        return bool(b["u"] <= t)
    if arm == "O2":
        return bool(b["s2"] is not None and b["s2"] >= t)
    if arm == "O3":
        return bool(b["s3"] is not None and b["s3"] >= t)
    if arm == "O4":
        return bool(b["s4"] is not None and b["s4"] >= t)
    if arm == "O5":
        return bool(b["s5"] is not None and b["s5"] >= t)
    if arm == "O6":
        return bool(lam is not None and lam >= t)
    if arm == "O7":
        return bool(p7 >= t)
    raise KeyError(arm)
