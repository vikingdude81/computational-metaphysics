"""v3 shared machinery: seed registry, exact L(E,n), Wilson CIs, O_EXCL writes.

Implements the round-2 review blocker fixes:
 - one-shot execution: registry reserves ranges BEFORE drawing; artifacts
   written with O_EXCL (overwrite refused);
 - corrected binomial/Wilson arithmetic (normal-approx Wilson, z given).
"""
import hashlib
import json
import math
import os
import statistics

SIGMA = 2.0
GRID_NAME = "exp-linspace(1,32,40)"
HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY = os.path.join(HERE, "..", "results", "seed_registry.json")

# Historical ranges (pre-registry), backfilled from PREREG v2/v2.2 bookkeeping.
HISTORICAL = [
    ("selftest+pilot", 0, 119),          # selftest 0-9, pilot 0-4, VOID v2 100-119
    ("registered-v2.1", 200, 219),
    ("followup-v2.2", 300, 319),
    ("calib-v2.1+v2.2 (union, overlap disclosed)", 900000, 979999),
    ("qa-smoke", 800000, 899999),
]


def load_registry():
    if os.path.exists(REGISTRY):
        with open(REGISTRY) as f:
            return json.load(f)
    reg = {"ranges": [dict(name=n, lo=lo, hi=hi, status="consumed")
                      for (n, lo, hi) in HISTORICAL]}
    return reg


def reserve(name, lo, hi):
    """Atomically reserve a seed range; fail closed on ANY overlap.
    Reservation before execution = one-shot enforcement."""
    reg = load_registry()
    for e in reg["ranges"]:
        if not (hi < e["lo"] or lo > e["hi"]):
            raise SystemExit(
                f"REGISTRY COLLISION: {name} [{lo},{hi}] overlaps "
                f"{e['name']} [{e['lo']},{e['hi']}] status={e['status']}")
    reg["ranges"].append(dict(name=name, lo=lo, hi=hi, status="reserved"))
    tmp = REGISTRY + ".tmp"
    with open(tmp, "w") as f:
        json.dump(reg, f, indent=1)
    os.replace(tmp, REGISTRY)
    print(f"registry: reserved {name} [{lo},{hi}]")


def mark_consumed(name):
    reg = load_registry()
    for e in reg["ranges"]:
        if e["name"] == name:
            e["status"] = "consumed"
    tmp = REGISTRY + ".tmp"
    with open(tmp, "w") as f:
        json.dump(reg, f, indent=1)
    os.replace(tmp, REGISTRY)


def L_of(E, n, sigma=SIGMA):
    """Exact inverted dosage law: L = 2*sigma*Phi^-1(1 - E/(2n))."""
    return 2.0 * sigma * statistics.NormalDist().inv_cdf(1.0 - E / (2.0 * n))


def p_event(L, n, sigma=SIGMA):
    return 2.0 * statistics.NormalDist().cdf(-L / (2.0 * sigma))


def wilson_ci(k, n, z):
    """Wilson interval for proportion k/n at one-sided z (z=1.96 -> 95%)."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1.0 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def wilson_upper(k, n, z=1.6449):
    return wilson_ci(k, n, z)[1]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write_new(path, obj):
    """O_EXCL: refuse to overwrite any existing artifact."""
    if os.path.exists(path):
        raise SystemExit(f"ONE-SHOT REFUSED: artifact exists, not overwriting: {path}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL)
    with os.fdopen(fd, "w") as f:
        json.dump(obj, f, indent=1)
    print(f"wrote {path}  sha256={sha256_file(path)}")
