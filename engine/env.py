"""Hidden-identification environments — Experiment 1 (Inaccessible Form). ENGINE v2.

An identification (lattice/wrap structure) influences every observation but is
never itself an observation. See docs/INACCESSIBLE_FORM_PREREG.md (v1) and
docs/PREREG_v2_AMENDMENT.md (dated amendment responding to the 2026-12-08
adversarial review; objection numbers cited below refer to that review).

v2 changes:
- Observer classes: A -> A0/A1 split [obj 10]; D -> D1/D2/D3 split [obj 7].
  D1's rotation preserves norms, so its failure is renamed SCRAMBLED, not
  isolated; D2 exposes the norm channel (radius adversary); D3
  (world-invariant local noise, no channel at all) is the genuinely isolated
  observer.
- Control environments for the support-boundary attack [obj 8]:
  bounded_uniform, trunc_gauss, wrapped_matched (inverse-CDF sampler with NO
  wrapping mechanism, density-matched to the wrapped torus channel).
"""
import numpy as np


def displacements(n, sigma, rng):
    """i.i.d. displacement vectors in the covering plane."""
    return rng.normal(0.0, sigma, size=(n, 2))


def channel(stream, kind, L1, L2):
    """Project covering-space displacements through the environment's identification."""
    out = stream.copy()
    if kind in ("torus", "cylinder"):
        out[:, 0] = (out[:, 0] + L1 / 2) % L1 - L1 / 2
    if kind == "torus":
        out[:, 1] = (out[:, 1] + L2 / 2) % L2 - L2 / 2
    elif kind not in ("torus", "cylinder", "plane"):
        raise ValueError(f"unknown environment kind: {kind}")
    return out


def _trunc_normal(mu, sigma, lo, hi, n, rng):
    out = np.empty(n)
    filled = 0
    while filled < n:
        batch = rng.normal(mu, sigma, size=(n - filled) * 2 + 8)
        keep = batch[(batch >= lo) & (batch < hi)]
        take = min(len(keep), n - filled)
        out[filled:filled + take] = keep[:take]
        filled += take
    return out


def periodized_cdf_grid(L, sigma, npts=4001):
    """CDF of the periodized Gaussian restricted to [-L/2, L/2) on a uniform grid."""
    xs = np.linspace(-L / 2.0, L / 2.0, npts)
    K = int(np.ceil(4.0 * sigma / L)) + 1
    shifts = np.arange(-K, K + 1) * L
    q = -0.5 * ((xs[:, None] - shifts[None, :]) / sigma) ** 2
    m = q.max(axis=1)
    dens = np.exp(q - m[:, None]).sum(axis=1) * np.exp(m)
    dens /= sigma * np.sqrt(2 * np.pi)
    step = xs[1] - xs[0]
    cdf = np.concatenate([[0.0], np.cumsum(0.5 * (dens[1:] + dens[:-1]) * step)])
    cdf /= cdf[-1]
    return xs, cdf


def wrapped_matched_1d(n, L, sigma, rng):
    """[obj 8] Control sampler: draws DIRECTLY on the fundamental domain from the
    density numerically identical to the wrapped torus channel, via inverse CDF.
    No wrap/fold mechanism anywhere in the generator. If a lattice-model calls
    this environment 'torus', it has identified a compatible DENSITY, not a
    mechanism."""
    xs, cdf = periodized_cdf_grid(L, sigma)
    u = rng.uniform(0.0, 1.0, size=n)
    return np.interp(u, cdf, xs)


def observer_stream(kind, L1, L2, sigma, n, oclass, seed):
    """Observation stream for one observer class in one environment.

    Classes (v2):
      A0: covering-space displacement stream — contains NO period information
          (equivalence class of 'ironically blind' observers [obj 10]);
          paired with the oracle A1 as the ceiling.
      B:  full 2-D manifestation stream (channel output).
      C:  1-D projection (x only).
      D1: SCRAMBLED — per-sample random rotation of the manifestation stream.
          Norm-preserving: retains all radial information [obj 7].
      D2: RADIUS-ONLY — observes ||O_i|| per sample (the channel D1 preserves).
      D3: ISOLATED — world-invariant local noise; the environment's
          identification influences NOTHING it sees (no channel involvement).

    Control environments (kind): bounded_uniform, trunc_gauss, wrapped_matched
    generate domain-supported samples with NO wrapping mechanism [obj 8]; they
    bypass the covering space, so A0 is invalid for them.
    """
    rng = np.random.default_rng(seed)
    if oclass == "D3":
        # genuinely isolated: local-frame Gaussian noise, channel never applied
        return rng.normal(0.0, sigma, size=(n, 2))
    if kind in ("bounded_uniform", "trunc_gauss", "wrapped_matched"):
        if kind == "bounded_uniform":
            obs = np.stack([rng.uniform(-L1 / 2, L1 / 2, size=n),
                            rng.uniform(-L2 / 2, L2 / 2, size=n)], axis=1)
        elif kind == "trunc_gauss":
            obs = np.stack([_trunc_normal(0.0, sigma, -L1 / 2, L1 / 2, n, rng),
                            _trunc_normal(0.0, sigma, -L2 / 2, L2 / 2, n, rng)], axis=1)
        else:
            obs = np.stack([wrapped_matched_1d(n, L1, sigma, rng),
                            wrapped_matched_1d(n, L2, sigma, rng)], axis=1)
        d = None
    else:
        d = displacements(n, sigma, rng)
        obs = channel(d, kind, L1, L2)
    if oclass == "A0":
        if d is None:
            raise ValueError("A0 (covering stream) requires a covering-space environment")
        return d
    if oclass == "B":
        return obs
    if oclass == "C":
        return obs[:, [0]]
    if oclass == "D1":
        th = rng.uniform(0.0, 2 * np.pi, size=n)
        x, y = obs[:, 0], obs[:, 1]
        return np.stack([x * np.cos(th) - y * np.sin(th),
                         x * np.sin(th) + y * np.cos(th)], axis=1)
    if oclass == "D2":
        return np.sqrt((obs ** 2).sum(axis=1))[:, None]
    raise ValueError(f"unknown observer class: {oclass}")
