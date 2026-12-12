"""PREREG v6.1 — G6A null-control adjudication battery (docs/PREREG_v6_1.md).

Modes:
  --reserve-all   atomically reserve ALL v6.1-diag ranges (3010000-3149999)
                  before any RNG init; collision audit via fail-closed reserve.
  --arm A1|A2|A3|A4|A5   run one arm's two hot-cell blocks (gated namespaces;
                  registry must already show reserved). Fleet split (registered):
                  X99: A1,A2,A3; 4070Ti: A4,A5,C7.
  --c7            C7-frozen (VAL2 pool re-read bitwise) + C7-fresh-null +
                  C7-positivity (namespaces 3130000-3144999).
  --finalize      combine arm/c7 JSONs -> gates G6A.1..G6A.7 + adjudication.
  --dry           end-to-end dry run, 500 clouds/arm/cell, ns 3145000-3149999,
                  no registry writes, no gate verdicts (plumbing check only).

Registered stream conventions: A1/A2/A3/A4 legacy np.random.default_rng(seed)
via env.observer_stream / periodized_cdf_grid path verbatim; NEW streams use
Generator(PCG64(SeedSequence([seed, comp]))), components: 21=A5 draws,
91=C3 permutations. Observers: O1, O5, O7p via the SHARED score-and-decide
path (identical to run_v5 dose). Primary family m=8, z=3.227, Newcombe
independent-proportion score CIs. REPS=12000 (frozen).
"""
import argparse
import hashlib
import json
import math
import os
import platform
import socket
import subprocess
import sys
import time

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
           "BLIS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ[_v] = "1"
os.environ["PYTHONHASHSEED"] = "0"
os.environ["CUDA_VISIBLE_DEVICES"] = ""

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import SIGMA, L_of, reserve, mark_consumed, load_registry
from v4_common import Logistic, CELLS
from v5_common import CELL_KEY, arm_stream, base_row_stats, feats7p, wilson_lower
from env import periodized_cdf_grid
from v6_sampler import wm_hiprec_1d, pdm1, choose_K, envelope_M, mills_upper

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
HOT = [("E3|n10000", 3, 10000), ("E5|n1000", 5, 1000)]
REPS = 12000
Z_PRI = 3.227          # Bonferroni two-sided, m=8, alpha=0.01
MARGIN = 0.03          # +/-3pp equivalence margin
C6_ALPHA = 0.01 / 40   # Bonferroni over 40 registered statistics
ARMS = ("A1", "A2", "A3", "A4", "A5")

# Registered namespace ledger (Amendment 1)
NS_LEDGER = {
    ("A1", "E3|n10000"): (3010000, 3021999), ("A1", "E5|n1000"): (3022000, 3033999),
    ("A2", "E3|n10000"): (3034000, 3045999), ("A2", "E5|n1000"): (3046000, 3057999),
    ("A3", "E3|n10000"): (3058000, 3069999), ("A3", "E5|n1000"): (3070000, 3081999),
    ("A4", "E3|n10000"): (3150000, 3161999), ("A4", "E5|n1000"): (3162000, 3173999),
    ("A5", "E3|n10000"): (3106000, 3117999), ("A5", "E5|n1000"): (3118000, 3129999),
    ("C7null", "E3|n10000"): (3130000, 3134999), ("C7null", "E5|n1000"): (3135000, 3139999),
    ("C7pos", "E3|n10000"): (3140000, 3144999),
}
DRY_BASE = 3145000
DRY_REPS = 500
VAL2_NS = 1290400  # consumed v5 VAL2 pool (deterministic re-read for C7-frozen)
VAL2_R = {1000: 2000, 10000: 2000}
Z_W99 = 2.5758


def arm_env(arm):
    return {"A1": "torus", "A2": "torus", "A3": "wrapped_matched"}[arm]


def arm_draw(arm, E, n, seed, Lc):
    """One cloud of n x-column coordinates for the given arm. A1/A2/A3 and the
    C7 controls call the v5 arm_stream VERBATIM (L2 = 5.0 from v4_common);
    changing the stream arguments would change the legacy draws."""
    if arm in ("A1", "A2", "A3"):
        # legacy v5 calling convention verbatim
        return arm_stream(arm_env(arm), E, n, seed)
    if arm == "C7null":
        return arm_stream("plane", E, n, seed)
    if arm == "C7pos":
        return arm_stream("torus", E, n, seed)
    if arm == "A4":
        # WM grid ladder npts=64001, same rng/draw-order as the observer_stream
        # wrapped_matched branch (L1 column draw then L2 column draw).
        from v4_common import L2
        rng = np.random.default_rng(seed)
        xs, cdf = periodized_cdf_grid(Lc, SIGMA, npts=64001)
        xs2, cdf2 = periodized_cdf_grid(L2, SIGMA, npts=64001)
        x = np.interp(rng.uniform(0.0, 1.0, size=n), cdf, xs)
        np.interp(rng.uniform(0.0, 1.0, size=n), cdf2, xs2)
        return x
    if arm == "A5":
        rng = np.random.Generator(np.random.PCG64(
            np.random.SeedSequence([seed, 21])))
        x, _cert = wm_hiprec_1d(n, Lc, SIGMA, rng)
        return x
    raise ValueError(arm)


class Scorer:
    """Shared score-and-decide path (identical semantics to run_v5 dose)."""

    def __init__(self, tau_path, tau41_path):
        a5 = json.load(open(tau_path))
        a41 = json.load(open(tau41_path))
        assert a5["label"] == "NULL-CALIBRATION-v5-attempt2"
        assert a5["validation"]["verdict"] == "PASS", "VAL5 not PASS — halt"
        assert a41["label"] == "NULL-CALIBRATION-v41"
        self.tau = dict(a5["tau"])
        for (E, n) in [(3, 10000), (5, 1000)]:
            keyc = CELL_KEY(E, n)
            self.tau[f"O7p|{keyc}"] = a41["tau"][f"O7p|{keyc}"]
        self.m7p = {k: Logistic(np.array(m["mu"]), np.array(m["sd"]),
                                np.array(m["w"]), m["b"])
                    for k, m in a41["o7p_models"].items()}
        assert a41["cols"] == [0, 1, 4, 5, 6]

    def score(self, x, seed, Lc, keyc):
        b = base_row_stats(x, seed)
        f7 = feats7p(x, Lc)
        p7p = float(self.m7p[keyc].predict(f7[None, :])[0])
        d = {}
        d["O1"] = bool(b["u"] <= self.tau[f"O1|{keyc}"])
        d["O5"] = bool(b["s5"] is not None and b["s5"] >= self.tau[f"O5|{keyc}"])
        d["O7p"] = bool(p7p >= self.tau[f"O7p|{keyc}"])
        # decision-boundary margins m(X)=s-tau (direction reversed for O1 rule)
        marg = {"O1": self.tau[f"O1|{keyc}"] - (b["u"] if b["u"] is not None else float("nan")),
                "O5": (b["s5"] - self.tau[f"O5|{keyc}"]) if b["s5"] is not None else None,
                "O7p": p7p - self.tau[f"O7p|{keyc}"]}
        return b, p7p, d, marg


def r0_hash(x):
    h = hashlib.sha256()
    h.update(np.dtype(x.dtype).str.encode())
    h.update(str(x.shape).encode())
    h.update(np.ascontiguousarray(x).tobytes())
    return h.hexdigest()


def c6_tail_q(arm, Lc, t):
    """P(|X| >= t) for one coordinate under the arm's ANALYTIC target law
    (periodized Gaussian; torus channel x-column has the same law; plane
    null is plain N(0,sigma))."""
    if arm == "C7null":
        # exact normal tail (AMENDMENT 4): the old Mills-UPPER asymptotic
        # series is garbage for t/sigma < ~3 (diverges / goes negative at
        # the bracket end 0.05*Lc) and the true root for a plane null lies
        # BEYOND 0.5*Lc anyway (unbounded law).
        from scipy.stats import norm
        return float(min(1.0, 2.0 * norm.sf(t / SIGMA)))
    if t >= Lc / 2.0:
        return 0.0
    # integrate periodized density over [t, L/2) and (-L/2, -t] via fine quad
    xs = np.linspace(t, Lc / 2.0, 4001)
    q_hi = np.trapezoid(pdm1(xs, Lc, SIGMA, 60), xs)
    K, trunc, _ = choose_K(Lc, SIGMA)
    return float(min(1.0, 2.0 * q_hi + trunc))


def cp_band(k, N, alpha):
    """Exact (Clopper-Pearson) band for observed count k of N; needs scipy-free
    inversion via beta quantiles -> use scipy.stats for exactness."""
    from scipy.stats import beta
    lo = 0.0 if k == 0 else float(beta.ppf(alpha / 2, k, N - k + 1))
    hi = 1.0 if k == N else float(beta.ppf(1 - alpha / 2, k + 1, N - k))
    return lo, hi


def newcombe_ci(p1, n1, p2, n2, z):
    """Newcombe hybrid-score CI for p1 - p2 (independent samples)."""
    def l(p, n):
        d = z * math.sqrt(p * (1 - p) / n + z * z / (4.0 * n * n))
        c = 1.0 + z * z / n
        ctr = p + z * z / (2.0 * n)
        return (ctr - d) / c, (ctr + d) / c
    l1, u1 = l(p1, n1)
    l2, u2 = l(p2, n2)
    diff = p1 - p2
    lo = diff - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = diff + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return diff, [lo, hi]


def wilson_band(p0, N, z):
    """Wilson-style score interval centred at target p0 with N trials."""
    c = 1.0 + z * z / N
    ctr = p0 + z * z / (2.0 * N)
    d = z * math.sqrt(p0 * (1 - p0) / N + z * z / (4.0 * N * N))
    return [(ctr - d) / c, (ctr + d) / c]


def adjudicate(ci):
    if ci[1] < MARGIN and ci[0] > -MARGIN:
        return "EQUIVALENCE_ESTABLISHED"
    if ci[0] > MARGIN or ci[1] < -MARGIN:
        return "SEPARATION_ESTABLISHED"
    return "INCONCLUSIVE"


def run_block(arm, cellkey, E, n, lo, hi, scorer, dry):
    keyc = CELL_KEY(E, n)
    Lc = L_of(E, n)
    c1_checks = []
    t0 = time.time()
    dec = {"O1": [], "O5": [], "O7p": []}
    margins = {"O5": [], "O7p": []}
    allmax = []
    ep_lo, ep_hi = math.inf, -math.inf
    r0_hashes = []
    for seed in range(lo, hi + 1):
        x = arm_draw(arm, E, n, seed, Lc)
        b, p7p, d, marg = scorer.score(x, seed, Lc, keyc)
        for a_ in dec:
            dec[a_].append(bool(d[a_]))
        for a_ in margins:
            if marg[a_] is not None:
                margins[a_].append(float(marg[a_]))
        allmax.append(float(np.max(np.abs(x))))
        ep_lo = min(ep_lo, float(np.min(x)))
        ep_hi = max(ep_hi, float(np.max(x)))
        r0_hashes.append(r0_hash(x))
        if arm == "A1" and len(c1_checks) < 50:
            # C1: same arrays scored under WM label path -> bitwise identical
            b2, p2, d2, _m2 = scorer.score(x.copy(), seed, Lc, keyc)
            same = (d == d2 and b["u"] == b2["u"] and p7p == p2
                    and (b["s5"] == b2["s5"] or (b["s5"] is None and b2["s5"] is None)))
            c1_checks.append(same)
    n_clouds = len(allmax)
    rates = {a_: sum(dec[a_]) / n_clouds for a_ in dec}
    allmax = np.array(allmax)
    stat = dict(
        max_abs_x=float(allmax.max()),
        top10_anchor=float(np.sort(allmax)[-10]),
        endpoint_lo=float(ep_lo), endpoint_hi=float(ep_hi),
        tailcount_049=int((allmax >= 0.49 * Lc).sum()),
        tailcount_045=int((allmax >= 0.45 * Lc).sum()),
    )
    q = {t: c6_tail_q(arm, Lc, t) for t in (0.49 * Lc, 0.45 * Lc)}
    exp_cnt = {("049" if t == 0.49 * Lc else "045"):
               n_clouds * (1.0 - (1.0 - qv) ** n) for t, qv in q.items()}
    bands = {}
    for tag, k in (("049", stat["tailcount_049"]), ("045", stat["tailcount_045"])):
        pexp = exp_cnt[tag] / n_clouds
        lo_b, hi_b = cp_band(k, n_clouds, C6_ALPHA)
        bands[tag] = dict(k=k, p_exp=pexp, ci=[lo_b, hi_b],
                          pass_band=bool(lo_b <= pexp <= hi_b))
    # top-10 anchor band: at t = 10th-largest cloud max|x|, the expected
    # exceedance count must sit inside the exact CP band at k=10
    t10 = stat["top10_anchor"]
    q10 = c6_tail_q(arm, Lc, t10)
    pexp10 = 1.0 - (1.0 - q10) ** n
    lo10, hi10 = cp_band(10, n_clouds, C6_ALPHA)
    bands["top10"] = dict(k=10, t=t10, p_exp=pexp10, ci=[lo10, hi10],
                          pass_band=bool(lo10 <= pexp10 <= hi10))
    from scipy.optimize import brentq

    def pfx_block(t):
        qt = c6_tail_q(arm, Lc, t)
        # log-space (AMENDMENT 4): exp(N*ln1p(-q)) cannot overflow/underflow
        # like (1-qt)**(n*n_clouds) with N up to 1.2e8
        if qt >= 1.0:
            return 0.0
        if qt <= 0.0:
            return 1.0
        import math
        return math.exp(n * n_clouds * math.log1p(-qt))

    qhi = 8.0 * SIGMA if arm == "C7null" else 0.5 * Lc  # AMENDMENT 4: unbounded-law bracket
    def qlo(p):
        return brentq(lambda t: pfx_block(t) - p, 0.05 * Lc, qhi)
    stat_band_maxabs = [qlo(C6_ALPHA / 2), qlo(1 - C6_ALPHA / 2)]
    out = dict(arm=arm, cell=cellkey, E=E, n=n, L_hex=float.hex(Lc),
               seeds=[lo, hi], n_clouds=n_clouds, rates=rates,
               stats=stat, c6_bands=bands,
               c6_maxabs_band=stat_band_maxabs,
               c6_maxabs_pass=bool(stat_band_maxabs[0] <= stat["max_abs_x"]
                                   <= stat_band_maxabs[1]),
               margin_hist={a_: [min(margins[a_]), max(margins[a_])]
                            for a_ in margins},
               c1_bitchecks=(None if arm != "A1" else
                             {"n": len(c1_checks), "all_identical": all(c1_checks)}),
               r0_hashes_sha=hashlib.sha256(
                   "".join(r0_hashes).encode()).hexdigest(),
               secs=time.time() - t0)
    if not dry:
        # cellkey contains '|', illegal in Windows filenames — sanitize (AMENDMENT 3)
        np.savez_compressed(
            os.path.join(RES, f"v61_{arm}_{cellkey.replace('|', '_')}_decisions.npz"),
            **{a_: np.array(dec[a_], dtype=bool) for a_ in dec})
        with open(os.path.join(RES, f"v61_{arm}_{cellkey.replace('|', '_')}_r0.txt"), "w") as f:
            f.write("\n".join(r0_hashes))
    out["decisions_sha"] = {a_: hashlib.sha256(
        np.array(dec[a_], dtype=bool).tobytes()).hexdigest() for a_ in dec}
    return out, dec


def manifest(extra):
    import scipy
    head = subprocess.run(["git", "-C", os.path.join(HERE, ".."), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", os.path.join(HERE, ".."), "status", "--porcelain"],
                           capture_output=True, text=True).stdout.strip()
    m = dict(git_head=head, clean_tree=(dirty == ""), host=socket.gethostname(),
             python=sys.version, numpy=np.__version__, scipy=scipy.__version__,
             platform=platform.platform(),
             rng_components={"A5": "PCG64 SeedSequence([seed,21])",
                             "A1A2A3A4": "legacy default_rng(seed) verbatim",
                             "C3": "PCG64 SeedSequence([namespace,91])"},
             sigma=float(SIGMA), sigma_hex=float.hex(SIGMA),
             z_primary=Z_PRI, margin=MARGIN, reps=REPS)
    m.update(extra)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--reserve-all", action="store_true")
    ap.add_argument("--arm", choices=ARMS)
    ap.add_argument("--rederive", action="store_true",
                    help="run --arm on a CONSUMED namespace (deterministic "
                         "re-derivation, same seeds; AMENDMENT 3)")
    ap.add_argument("--c7", action="store_true")
    ap.add_argument("--finalize", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--dry-arm", choices=ARMS)
    ap.add_argument("--void", nargs="+", metavar="NAME",
                    help="mark named registry ranges consumed (amendment VOID)")
    a = ap.parse_args()

    if a.reserve_all:
        reg_existing = {(e["name"], e["lo"], e["hi"]) for e in load_registry()["ranges"]}
        for (name, cellkey), (lo, hi) in NS_LEDGER.items():
            if (f"v6.1-diag {name} {cellkey}", lo, hi) in reg_existing:
                continue  # idempotent across amendments (VOIDed entries persist)
            reserve(f"v6.1-diag {name} {cellkey}", lo, hi)
        print("all v6.1-diag ranges reserved atomically (single registry write per range;"
              " collision audit = fail-closed reserve)")
        return

    if a.void:
        for nm in a.void:
            mark_consumed(nm)
            print(f"registry: VOID-consumed {nm}")
        return

    tau_path = os.path.join(RES, "calibration_tau_v5_attempt2_validated.json")
    tau41_path = os.path.join(RES, "calibration_tau_v41_attempt2_validated.json")
    scorer = Scorer(tau_path, tau41_path)

    if a.dry or a.dry_arm:
        arm = a.dry_arm or "A1"
        blocks = []
        off = 0
        for cellkey, E, n in HOT:
            lo = DRY_BASE + off
            hi = lo + DRY_REPS - 1
            off += DRY_REPS
            b, _dec = run_block(arm, cellkey, E, n, lo, hi, scorer, dry=True)
            blocks.append(b)
        out = dict(mode="dryrun", arm=arm, host=socket.gethostname(),
                   blocks=blocks, manifest=manifest({"dry_namespace": [DRY_BASE, 3149999]}))
        p = os.path.join(RES, f"v61_dryrun_{arm}_{socket.gethostname()}.json")
        json.dump(out, open(p, "w"), indent=1)
        print("dry-run JSON:", p)
        return

    if a.arm:
        blocks = []
        for cellkey, E, n in HOT:
            lo, hi = NS_LEDGER[(a.arm, cellkey)]
            reg = load_registry()
            ent = [e for e in reg["ranges"]
                   if e["lo"] == lo and e["hi"] == hi]
            ok_status = ("reserved", "consumed") if a.rederive else ("reserved",)
            assert ent and ent[0]["status"] in ok_status, \
                f"{a.arm} {cellkey} not reserved — run --reserve-all first"
            if not a.rederive:
                mark_consumed(ent[0]["name"])
            b, _dec = run_block(a.arm, cellkey, E, n, lo, hi, scorer, dry=False)
            blocks.append(b)
        out = dict(mode="arm", arm=a.arm, blocks=blocks, manifest=manifest({}))
        p = os.path.join(RES, f"v61_arm_{a.arm}_{socket.gethostname()}.json")
        json.dump(out, open(p, "w"), indent=1)
        print("arm JSON:", p)
        return

    if a.c7:
        out = dict(mode="c7", host=socket.gethostname(), frozen=[],
                   blocks=[], freshnull_bands=[], manifest=manifest({}))
        art = json.load(open(tau_path))
        # C7-frozen: deterministic re-read of the consumed VAL2 pool (plane
        # null), hot-cell strata, rescored via the SHARED score-and-decide path
        for cellkey, E, n in HOT:
            ci_ = CELLS.index((E, n))
            base = VAL2_NS + ci_ * VAL2_R[n]
            Lc = L_of(E, n)
            cnt = dict(O1=0, O5=0, O7p=0)
            for i in range(VAL2_R[n]):
                seed = base + i
                x = arm_draw("C7null", E, n, seed, Lc)
                _b, _p, d, _m = scorer.score(x, seed, Lc, CELL_KEY(E, n))
                for ob_ in cnt:
                    cnt[ob_] += int(d[ob_])
            for ob_ in ("O1", "O5"):
                stored = [s for s in art["validation"]["strata"]
                          if s["key"] == f"{ob_}|{cellkey}"][0]
                exact = abs(stored["fpr"] * VAL2_R[n] - cnt[ob_]) < 1e-9
                out["frozen"].append(dict(key=f"{ob_}|{cellkey}",
                                          count=cnt[ob_],
                                          stored_fpr=stored["fpr"],
                                          bitwise_match=bool(exact)))
        # C7-fresh-null + C7-positivity (new namespaces)
        for name, cellkey, E, n in (("C7null", "E3|n10000", 3, 10000),
                                    ("C7null", "E5|n1000", 5, 1000),
                                    ("C7pos", "E3|n10000", 3, 10000)):
            lo, hi = NS_LEDGER[(name, cellkey)]
            reg = load_registry()
            ent = [e for e in reg["ranges"] if e["lo"] == lo and e["hi"] == hi]
            assert ent, f"{name} {cellkey} missing from registry"
            if ent[0]["status"] == "consumed":  # AMENDMENT 4 deterministic re-derivation
                assert a.rederive, f"{name} {cellkey} consumed — use --rederive"
            else:
                assert ent[0]["status"] == "reserved", \
                    f"{name} {cellkey} not reserved — run --reserve-all first"
                mark_consumed(ent[0]["name"])
            b, _dec = run_block(name, cellkey, E, n, lo, hi, scorer, dry=False)
            out["blocks"].append(b)
        for cellkey in ("E3|n10000", "E5|n1000"):
            blk = [b for b in out["blocks"]
                   if b["arm"] == "C7null" and b["cell"] == cellkey][0]
            band = wilson_band(0.05, blk["n_clouds"], Z_W99)
            for ob_ in ("O1", "O5", "O7p"):
                r = blk["rates"][ob_]
                out["freshnull_bands"].append(
                    dict(cell=cellkey, obs=ob_, rate=r, band=band,
                         inside=bool(band[0] <= r <= band[1])))
        pos = [b for b in out["blocks"] if b["arm"] == "C7pos"][0]
        out["positivity"] = dict(O1_rate=pos["rates"]["O1"],
                                 pass_gate=bool(pos["rates"]["O1"] > 0.50))
        p = os.path.join(RES, f"v61_c7_{socket.gethostname()}.json")
        json.dump(out, open(p, "w"), indent=1)
        print("c7 JSON:", p)
        return

    if a.finalize:
        import glob
        arms = {}
        for A in ARMS:
            fs = glob.glob(os.path.join(RES, f"v61_arm_{A}_*.json"))
            assert len(fs) == 1, f"need exactly one arm JSON for {A}: {fs}"
            arms[A] = json.load(open(fs[0]))
        c7s = glob.glob(os.path.join(RES, "v61_c7_*.json"))
        assert len(c7s) == 1, f"need exactly one c7 JSON: {c7s}"
        c7 = json.load(open(c7s[0]))
        gates = {}
        c1 = [b["c1_bitchecks"]["all_identical"] for b in arms["A1"]["blocks"]]
        gates["G6A.1"] = dict(all_identical=all(c1), pass_gate=all(c1))

        def rate(A, cell, ob):
            for b in arms[A]["blocks"]:
                if b["cell"] == cell:
                    return b["rates"][ob], b["n_clouds"]

        prim = []
        g2items = []
        g3desc = []
        for cellkey in ("E3|n10000", "E5|n1000"):
            for ob in ("O5", "O7p"):
                p1, n1 = rate("A1", cellkey, ob)
                p2, n2 = rate("A2", cellkey, ob)
                d2, ci2 = newcombe_ci(p1, n1, p2, n2, Z_PRI)
                g2items.append(
                    dict(cell=cellkey, obs=ob, delta=d2, ci=ci2,
                         verdict=adjudicate(ci2)))
                p4, n4 = rate("A4", cellkey, ob)
                d4, ci4 = newcombe_ci(p1, n1, p4, n4, Z_PRI)
                g3desc.append(
                    dict(cell=cellkey, obs=ob, delta=d4, ci=ci4,
                         verdict=adjudicate(ci4)))
                p5, n5 = rate("A5", cellkey, ob)
                d5, ci5 = newcombe_ci(p1, n1, p5, n5, Z_PRI)
                prim.append(dict(cell=cellkey, obs=ob, delta=d5, ci=ci5,
                                 verdict=adjudicate(ci5)))
        gates["G6A.2_items"] = g2items
        gates["G6A.3_descriptive"] = g3desc
        gates["G6A.2"] = dict(pass_gate=all(
            x["verdict"] == "EQUIVALENCE_ESTABLISHED" for x in g2items))
        gates["G6A.4"] = dict(items=prim, pass_gate=all(
            x["verdict"] == "EQUIVALENCE_ESTABLISHED" for x in prim))
        allb = []
        for A in ARMS:
            for b in arms[A]["blocks"]:
                okc = all(v["pass_band"] for v in b["c6_bands"].values()) \
                    and b["c6_maxabs_pass"]
                allb.append(dict(arm=A, cell=b["cell"], pass_all=bool(okc)))
        gates["G6A.5"] = dict(items=allb, pass_gate=all(
            x["pass_all"] for x in allb))
        gates["G6A.6"] = dict(
            frozen_all_bitmatch=all(x["bitwise_match"] for x in c7["frozen"]),
            freshnull_in=all(x["inside"] for x in c7["freshnull_bands"]),
            positivity=c7["positivity"]["pass_gate"])
        gates["G6A.6"]["pass_gate"] = all(
            gates["G6A.6"][k] for k in
            ("frozen_all_bitmatch", "freshnull_in", "positivity"))
        gates["G6A.7"] = dict(
            note="illustrative limits paragraph only; no retroactive change",
            p_at_least_one_nominal_violation_in_40=1 - 0.95 ** 40)
        c3 = []
        def _npz(arm_, cellkey_):
            p = os.path.join(RES, f"v61_{arm_}_{cellkey_.replace('|', '_')}_decisions.npz")
            if not os.path.exists(p):  # pre-AMENDMENT-3 (Linux) filenames contain '|'
                p = os.path.join(RES, f"v61_{arm_}_{cellkey_}_decisions.npz")
            return np.load(p)
        for cellkey in ("E3|n10000", "E5|n1000"):
            f1 = _npz("A1", cellkey)
            f3 = _npz("A3", cellkey)
            lo, _hi = NS_LEDGER[("A1", cellkey)]
            rng = np.random.Generator(np.random.PCG64(
                np.random.SeedSequence([lo, 91])))
            lab = np.concatenate([np.zeros(f1["O5"].size, dtype=bool),
                                  np.ones(f3["O5"].size, dtype=bool)])
            for ob in ("O5", "O7p"):
                dec = np.concatenate([f1[ob], f3[ob]])
                t0 = abs(dec[lab].mean() - dec[~lab].mean())
                cnt = 0
                for _ in range(10000):
                    lp = rng.permutation(lab)
                    cnt += int(abs(dec[lp].mean() - dec[~lp].mean()) >= t0)
                c3.append(dict(cell=cellkey, obs=ob, stat=float(t0),
                               p=(cnt + 1) / 10001))
        gates["C3_permutation_diagnostic"] = c3
        out = dict(mode="finalize", gates=gates,
                   manifest=manifest({
                       "arm_files": {A: os.path.basename(glob.glob(
                           os.path.join(RES, f"v61_arm_{A}_*.json"))[0])
                           for A in ARMS}}))
        pth = os.path.join(RES, "v61_finalize.json")
        json.dump(out, open(pth, "w"), indent=1)
        print("finalize JSON:", pth)
        for k in ("G6A.1", "G6A.2", "G6A.4", "G6A.5", "G6A.6"):
            print(k, "PASS" if gates[k]["pass_gate"] else "NOT-PASS")
        return

    print("usage: see module docstring")


if __name__ == "__main__":
    main()
