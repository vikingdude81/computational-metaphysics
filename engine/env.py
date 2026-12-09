"""Hidden-identification environments — Experiment 1 (Inaccessible Form).

An identification (lattice/wrap structure) influences every observation but is
never itself an observation. See docs/INACCESSIBLE_FORM_PREREG.md.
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


def observer_stream(kind, L1, L2, sigma, n, oclass, seed):
    """Observation stream for one observer class in one environment.

    A: direct (covering space; oracle ceiling)
    B: full 2-D manifestation stream
    C: 1-D projection (x only)
    D: isolated (per-sample random rotation of the manifestation stream)
    """
    rng = np.random.default_rng(seed)
    d = displacements(n, sigma, rng)
    obs = channel(d, kind, L1, L2)
    if oclass == "A":
        return d
    if oclass == "B":
        return obs
    if oclass == "C":
        return obs[:, [0]]
    if oclass == "D":
        th = rng.uniform(0.0, 2 * np.pi, size=n)
        x, y = obs[:, 0], obs[:, 1]
        return np.stack([x * np.cos(th) - y * np.sin(th),
                         x * np.sin(th) + y * np.cos(th)], axis=1)
    raise ValueError(f"unknown observer class: {oclass}")
