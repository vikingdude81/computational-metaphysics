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
import time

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


_REG_SEEN = False


def load_registry():
    global _REG_SEEN
    if os.path.exists(REGISTRY):
        _REG_SEEN = True
        with open(REGISTRY) as f:
            return json.load(f)
    if _REG_SEEN:
        # external review 2026-12-26: refuse silent re-initialization after
        # the production registry vanished mid-process (data-loss guard).
        raise SystemExit("REGISTRY VANISHED mid-session; refusing to "
                         "reinitialize from HISTORICAL — investigate.")
    reg = {"ranges": [dict(name=n, lo=lo, hi=hi, status="consumed")
                      for (n, lo, hi) in HISTORICAL]}
    return reg


def _reg_lock():
    """Exclusive cross-process lock around read-check-update (reserve and
    mark_consumed): the os.replace is atomic but the read-check-write cycle
    is not, so two writers could both pass the overlap check. O_EXCL spin
    lock; 30 s timeout then fail closed."""
    lock = REGISTRY + ".lock"
    t0 = time.time()
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            return fd, lock
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(lock) > 120:
                    os.remove(lock)  # stale lock from a dead writer
                    continue
            except OSError:
                pass
            if time.time() - t0 > 30:
                raise SystemExit("REGISTRY LOCK TIMEOUT (30 s): another "
                                 "writer active or stale lock.")
            time.sleep(0.1)


def reserve(name, lo, hi):
    """Atomically reserve a seed range; fail closed on ANY overlap.
    Reservation before execution = one-shot enforcement."""
    fd, lock = _reg_lock()
    try:
        reg = load_registry()
        for e in reg["ranges"]:
            if not (hi < e["lo"] or lo > e["hi"]):
                raise SystemExit(
                    f"REGISTRY COLLISION: {name} [{lo},{hi}] overlaps "
                    f"{e['name']} [{e['lo']},{e['hi']}] status={e['status']}")
        reg["ranges"].append(dict(name=name, lo=lo, hi=hi, status="reserved"))
        tmp = f"{REGISTRY}.tmp.{os.getpid()}"
        with open(tmp, "w") as f:
            json.dump(reg, f, indent=1)
        os.replace(tmp, REGISTRY)
    finally:
        os.close(fd)
        os.remove(lock)
    print(f"registry: reserved {name} [{lo},{hi}]")


def mark_consumed(name):
    fd, lock = _reg_lock()
    try:
        reg = load_registry()
        for e in reg["ranges"]:
            if e["name"] == name:
                e["status"] = "consumed"
        tmp = f"{REGISTRY}.tmp.{os.getpid()}"
        with open(tmp, "w") as f:
            json.dump(reg, f, indent=1)
        os.replace(tmp, REGISTRY)
    finally:
        os.close(fd)
        os.remove(lock)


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
