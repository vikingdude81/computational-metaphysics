"""v5 shared machinery: five-arm environment streams, blind pooled learner
features, unified O5 stat+Lhat, McNemar helpers. See docs/PREREG_v5.md.
"""
import fractions
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env import observer_stream
from observers import axis_stat, axis_loglik, unwrapped_loglik
from v3_common import SIGMA, L_of
from v4_common import GRID40, GRIDC, L2

ENVS = ("plane", "torus", "trunc_gauss", "bounded_uniform", "wrapped_matched")
CELLS = [(E, n) for E in (1, 3, 5, 10) for n in (1000, 10000)]
CELL_KEY = lambda E, n: f"E{E}|n{n}"


def arm_stream(env, E, n, seed):
    """x-axis column of the B-class stream for one environment arm."""
    Lc = L_of(E, n)
    return observer_stream(env, Lc, L2, SIGMA, n, "B", seed)[:, 0]


def o5_stat_Lhat(x):
    """(stat, Lhat): stat is BIT-IDENTICAL to v4_common.o5_stat; Lhat is the
    combined coarse+fine argmax period (None if INVALID_FIT)."""
    ll = np.array([axis_loglik(x, L, SIGMA) for L in GRIDC])
    if not np.isfinite(ll).any():
        return None, None
    i = int(np.argmax(ll))
    lo, hi = GRIDC[max(i - 1, 0)], GRIDC[min(i + 1, len(GRIDC) - 1)]
    fine = np.linspace(lo, hi, 200)
    llf = np.array([axis_loglik(x, L, SIGMA) for L in fine])
    best = float(ll[i])
    Lhat = float(GRIDC[i])
    if np.isfinite(llf).any():
        j = int(np.argmax(llf))
        if float(llf[j]) > best:
            best = float(llf[j])
            Lhat = float(fine[j])
    return (best - unwrapped_loglik(x, SIGMA)) / len(x), Lhat


def feats8(x, s2_raw, s2_none):
    """O8 blind-learner feature vector = v4 O7 feature cols [0,1,2,3,4,5]
    (identical to O7′ feature set minus the cell-L feature)."""
    ax = np.abs(x)
    return np.array([float(np.max(ax)), float(np.mean(x * x)),
                     s2_raw if s2_raw is not None else 0.0,
                     1.0 if s2_none else 0.0,
                     float(np.mean(ax >= 1.0)),
                     float(np.mean(ax >= 2.0))], dtype=float)


def feats7p(x, Lc):
    """v4.1 frozen O7′ sliced fast path (cols 0,1,4,5,6)."""
    ax = np.abs(x)
    return np.array([float(np.max(ax)), float(np.mean(x * x)),
                     float(np.mean(ax >= 1.0)), float(np.mean(ax >= 2.0)),
                     float(np.mean(ax >= Lc / 4.0))], dtype=float)


def base_row_stats(x, seed):
    """Everything one dose/calib stream needs (single pass)."""
    s2 = axis_stat(x, SIGMA, GRID40)
    s5, Lhat = o5_stat_Lhat(x)
    return dict(u=2.0 * float(np.max(np.abs(x))), s2=s2, s5=s5, Lhat=Lhat)


# ---------------- paired statistics (registered) ----------------

def mcnemar_p(b, c):
    # Exact two-sided exact-binomial McNemar. Fixed 2026-12-26 after external
    # review flagged that sum(comb)*0.5**n underflows to 0 (OverflowError via
    # int*0.0 handling / spurious p=0) for discordant counts >~1000, i.e. the
    # scale of the Warp planning batteries. math.ldexp scales the exact
    # integer tail by 2^-n without float underflow. Small-count values are
    # bit-identical to the old implementation, so all registered v5/v6
    # adjudications are unchanged.
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail_int = sum(math.comb(n, i) for i in range(k + 1))
    # Fraction keeps the exact integer/2^n ratio; float() rounds correctly and
    # underflows to 0.0 only when p < 5e-324 (true zero for all inference).
    return min(1.0, 2.0 * float(fractions.Fraction(tail_int, 1 << n)))


def paired_ci(b, c, N, z=1.96):
    d = (b - c) / N
    se = math.sqrt(b + c) / N
    return d, (max(-1.0, d - z * se), min(1.0, d + z * se))


def two_prop_ci(p1, n1, p2, n2, z=1.96):
    d = p1 - p2
    se = math.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return d, (d - z * se, d + z * se)


def wilson_lower(k, N, z):
    if N == 0:
        return 0.0
    p = k / N
    d = 1 + z * z / N
    cc = (p + z * z / (2 * N)) / d
    h = z * math.sqrt(p * (1 - p) / N + z * z / (4 * N * N)) / d
    return max(0.0, cc - h)
