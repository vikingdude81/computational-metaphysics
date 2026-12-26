"""Warp GPU planning battery for the CM lane — EXPLORATORY PLANNING tool.

Design (deliberate, preserves the seed-registry audit discipline):
  * STREAMS stay numpy-exact: arm_stream(env, E, n, seed) via
    default_rng(seed) PCG64 — bit-identical to the registered v5 path.
    So the Warp lane can RE-DERIVE stats on already-consumed namespaces
    (AMENDMENT-3 rule: identical seeds => identical streams => zero
    cherry-pick opportunity) and plan in new namespaces only with a
    registry reserve.
  * The MLE surface (u, s2 on GRID40, s5 on GRIDC+200-step refine) runs
    as two Warp launches per stream-chunk (row x candidate + row x refine
    step) — that's the 75 ms/stream CPU cost.
  * Fidelity gate: per-row |ds2|,|ds5| vs the committed v5 dose artifact
    (atol gate) + decision-flag agreement.

Modes:
  --mode verify   re-derive the committed v5 dose rows (consumed ns,
                  free) and compare stats + d_O1/d_O2/d_O5 flags.
  --mode plan     fresh planning draw (reserves ns at 4000000+, consumes
                  + writes results/warp_plan_<date>.json with rates+CIs)
                  for prospective power analysis at high reps.

This tool NEVER writes to registered artifacts and never re-draws
registered namespaces for anything but re-derivation comparison.
"""
import argparse
import datetime
import json
import os
import sys
import time

import numpy as np
import warp as wp

ENGINE = os.environ.get("CM_ENGINE", r"E:\computational-metaphysics\engine")
sys.path.insert(0, ENGINE)
RES = os.path.normpath(os.path.join(ENGINE, "..", "results"))

from v3_common import reserve, mark_consumed, write_new, sha256_file
from v4_common import GRID40, GRIDC
from v5_common import ENVS, CELLS, CELL_KEY, arm_stream

SIGMA = 2.0
SQ2PI = np.sqrt(2.0 * np.pi)
NEG = -1e308  # invalid sentinel (float-safe for all real ll magnitudes)

PLAN_NS = 4000000  # planning-only namespace, above every historical entry

wp.init()


# ---------------- Warp kernel: one thread per stream ----------------

# float64 literals must go through wp.constant (np.float64 globals are
# captured as numpy types and have no mul overload in Warp 1.20 codegen)
C4 = wp.constant(np.float64(4.0))
C05 = wp.constant(np.float64(0.5))
CNEG05 = wp.constant(np.float64(-0.5))
CINV199 = wp.constant(np.float64(1.0 / 199.0))
CBIG_NEG = wp.constant(np.float64(-1e300))
CTHRESH = wp.constant(np.float64(-1e299))
NEG_F64 = wp.constant(np.float64(-1e308))  # invalid sentinel in outputs


@wp.func
def ll_at(X: wp.array(dtype=wp.float64), off: wp.int32, n: wp.int32,
          L: wp.float64, sigma: wp.float64, logsq: wp.float64):
    """Total log-lik of one stream under periodized Gaussian at L.
    DOMAIN_VIOLATION (maxabs>=L/2 handled by caller precheck) => NEG."""
    K = int(wp.ceil(wp.float64(4.0) * sigma / L)) + 1
    acc = wp.float64(0.0)
    for i in range(n):
        xi = X[off + i]
        m = wp.float64(-1e300)
        for kk in range(-K, K + 1):
            d = (xi - wp.float64(kk) * L) / sigma
            q = wp.float64(-0.5) * d * d
            if q > m:
                m = q
        s = wp.float64(0.0)
        for kk in range(-K, K + 1):
            d = (xi - wp.float64(kk) * L) / sigma
            s += wp.exp(wp.float64(-0.5) * d * d - m)
        acc += wp.log(s) + m
    return acc - wp.float64(n) * logsq


@wp.kernel
def ll_matrix(X: wp.array(dtype=wp.float64),
              maxabs: wp.array(dtype=wp.float64),
              GCAT: wp.array(dtype=wp.float64),
              n: wp.int32, sigma: wp.float64, logsq: wp.float64,
              LL: wp.array(dtype=wp.float64)):
    """One thread per (row, candidate): total ll under periodized Gaussian.
    DOMAIN_VIOLATION (maxabs >= L/2) writes the sentinel."""
    t = wp.tid()
    c = t % 440
    b = t // 440
    L = GCAT[c]
    if maxabs[b] >= wp.float64(0.5) * L:
        LL[t] = wp.float64(-1e308)
        return
    LL[t] = ll_at(X, b * n, n, L, sigma, logsq)


@wp.kernel
def ll_refine(X: wp.array(dtype=wp.float64),
              maxabs: wp.array(dtype=wp.float64),
              LR: wp.array(dtype=wp.float64),
              n: wp.int32, sigma: wp.float64, logsq: wp.float64,
              LLR: wp.array(dtype=wp.float64)):
    """One thread per (row, fine step): ll under the 200-step refine grid."""
    t = wp.tid()
    b = t // 200
    L = LR[t]
    if maxabs[b] >= wp.float64(0.5) * L:
        LLR[t] = wp.float64(-1e308)
        return
    LLR[t] = ll_at(X, b * n, n, L, sigma, logsq)


# ---------------- host side ----------------

def gen_group(env, E, n, seeds):
    """numpy-exact streams for one (env, cell) group; returns X flat,
    maxabs, ll0."""
    X = np.empty((len(seeds), n))
    for i, seed in enumerate(seeds):
        X[i] = arm_stream(env, E, n, seed)
    ma = np.abs(X).max(axis=1)
    ll0 = -0.5 * np.sum((X / SIGMA) ** 2, axis=1) - n * np.log(SIGMA * SQ2PI)
    return X, ma, ll0


GRIDCAT = np.concatenate([GRID40, GRIDC])  # 40 + 400 candidates
LOGSQ = float(np.log(SIGMA * SQ2PI))


def warp_group(X, ma, ll0, device, chunk=1024):
    """(s2, s5, Lhat) per row via two GPU launches per chunk; argmax +
    refine combine on host (numpy), same tie rules as o5_stat_Lhat."""
    rows, n = X.shape
    S2 = np.empty(rows); S5 = np.empty(rows); LH = np.empty(rows)
    gcat = wp.array(GRIDCAT, dtype=wp.float64, device=device)
    jj = np.arange(200, dtype=float) / 199.0
    for a in range(0, rows, chunk):
        b = min(a + chunk, rows)
        m = b - a
        Xd = wp.array(np.ascontiguousarray(X[a:b]).reshape(-1),
                      dtype=wp.float64, device=device)
        mad = wp.array(ma[a:b], dtype=wp.float64, device=device)
        llD = wp.empty(m * 440, dtype=wp.float64, device=device)
        wp.launch(ll_matrix, dim=m * 440,
                  inputs=[Xd, mad, gcat, np.int32(n), np.float64(SIGMA),
                          np.float64(LOGSQ), llD], device=device)
        LL = llD.numpy().reshape(m, 440)
        # O2: max over GRID40 cols
        c2 = LL[:, :40]
        ok2 = c2.max(axis=1) > NEG / 2
        S2[a:b] = np.where(ok2, (c2.max(axis=1) - ll0[a:b]) / n, NEG)
        # O5 coarse: max over GRIDC cols
        c5 = LL[:, 40:]
        okc = c5.max(axis=1) > NEG / 2
        bi = np.argmax(np.where(c5 > NEG / 2, c5, NEG), axis=1)
        # refine grids per row
        lo = GRIDC[np.maximum(bi - 1, 0)]; hi = GRIDC[np.minimum(bi + 1, 399)]
        LRm = lo[:, None] + (hi - lo)[:, None] * jj[None, :]
        LRD = wp.array(LRm.reshape(-1), dtype=wp.float64, device=device)
        llRD = wp.empty(m * 200, dtype=wp.float64, device=device)
        wp.launch(ll_refine, dim=m * 200,
                  inputs=[Xd, mad, LRD, np.int32(n), np.float64(SIGMA),
                          np.float64(LOGSQ), llRD], device=device)
        LLR = llRD.numpy().reshape(m, 200)
        bf = LLR.max(axis=1)
        bj = np.argmax(np.where(LLR > NEG / 2, LLR, NEG), axis=1)
        best = c5[np.arange(m), bi]
        use_f = okc & (bf > NEG / 2) & (bf > best)
        bv = np.where(use_f, bf, best)
        lh = np.where(use_f, LRm[np.arange(m), bj], GRIDC[bi])
        S5[a:b] = np.where(okc, (bv - ll0[a:b]) / n, NEG)
        LH[a:b] = np.where(okc, lh, NEG)
    return S2, S5, LH


def do_verify(args):
    art = json.load(open(os.path.join(RES, "followup_v5_2026-12-11.json")))
    tau = json.load(open(os.path.join(RES, "calibration_tau_v5_attempt2_validated.json")))["tau"]
    rows_by = art["cells"]
    dev = args.device
    t0 = time.time()
    tot = bad = flip = 0
    worst_s2 = worst_s5 = 0.0
    for key, rows in sorted(rows_by.items()):
        parts = key.split("|")
        env = parts[0]
        keyc = "|".join(parts[1:])
        E = int(keyc.split("|")[0][1:])
        n = int(keyc.split("n")[1])
        seeds = [r["seed"] for r in rows][:args.limit]
        rows = rows[:args.limit]
        X, ma, ll0 = gen_group(env, E, n, seeds)
        S2, S5, LH = warp_group(X, ma, ll0, dev)
        u = 2.0 * ma
        for i, r in enumerate(rows):
            tot += 1
            ds2 = abs(S2[i] - r["s2"]) if r["s2"] is not None else (
                1.0 if S2[i] > NEG / 2 else 0.0)
            ds5 = abs(S5[i] - r["s5"]) if r["s5"] is not None else (
                1.0 if S5[i] > NEG / 2 else 0.0)
            worst_s2 = max(worst_s2, ds2); worst_s5 = max(worst_s5, ds5)
            if ds2 > args.atol or ds5 > args.atol:
                bad += 1
            dO2 = bool(S2[i] > NEG / 2 and S2[i] >= tau[f"O2|{keyc}"])
            dO5 = bool(S5[i] > NEG / 2 and S5[i] >= tau[f"O5|{keyc}"])
            dO1 = bool(u[i] <= tau[f"O1|{keyc}"])
            if dO1 != r["d_O1"] or dO2 != r["d_O2"] or dO5 != r["d_O5"]:
                flip += 1
        print(f"[verify] {key} done ({time.time()-t0:.0f}s)", flush=True)
    print(f"VERIFY rows={tot} stat-mismatch(atol {args.atol})={bad} "
          f"decision-flips={flip} worst|ds2|={worst_s2:.2e} "
          f"worst|ds5|={worst_s5:.2e} wall={time.time()-t0:.1f}s")


def do_plan(args):
    reps = args.reps
    date = datetime.date.today().isoformat()
    tau = json.load(open(os.path.join(RES, "calibration_tau_v5_attempt2_validated.json")))["tau"]
    dev = args.device
    out = dict(label="WARP-PLAN-BATTERY", status="EXPLORATORY-PLANNING",
               date=date, reps=reps, ns_base=PLAN_NS, device=dev,
               note=("planning lane: streams are numpy-exact PCG64 on a FRESH "
                     "reserved namespace; used only for prospective power "
                     "analysis, never quoted as registered evidence"),
               cells={})
    idx = 0
    t0 = time.time()
    for env in ENVS:
        for (E, n) in CELLS:
            keyc = CELL_KEY(E, n)
            lo = PLAN_NS + idx * reps
            hi = lo + reps - 1
            reserve(f"warp-plan-{date} {env} E{E} n{n}", lo, hi)
            seeds = range(lo, hi + 1)
            X, ma, ll0 = gen_group(env, E, n, seeds)
            S2, S5, LH = warp_group(X, ma, ll0, dev)
            u = 2.0 * ma
            d1 = int(np.sum(u <= tau[f"O1|{keyc}"]))
            v2 = S2 > NEG / 2
            v5 = S5 > NEG / 2
            d2 = int(np.sum(v2 & (S2 >= tau[f"O2|{keyc}"])))
            d5 = int(np.sum(v5 & (S5 >= tau[f"O5|{keyc}"])))
            out["cells"][f"{env}|{keyc}"] = dict(
                ns=[lo, hi], reps=reps,
                inv2=int(reps - np.sum(v2)), inv5=int(reps - np.sum(v5)),
                o1=d1, o2=d2, o5=d5)
            print(f"[plan] {env}|{keyc} o1={d1} o2={d2} o5={d5} "
                  f"({time.time()-t0:.0f}s)", flush=True)
            idx += 1
            mark_consumed(f"warp-plan-{date} {env} E{E} n{n}")
    out["wall_s"] = round(time.time() - t0, 1)
    p = os.path.join(RES, f"warp_plan_{date}.json")
    write_new(p, json.dumps(out, indent=1))
    print(f"PLAN wall={out['wall_s']}s artifact={p} sha={sha256_file(p)[:8]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["verify", "plan"], required=True)
    ap.add_argument("--device", default="cuda:0")
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--atol", type=float, default=1e-9)
    ap.add_argument("--limit", type=int, default=10 ** 9)
    a = ap.parse_args()
    wp.init()
    if a.mode == "verify":
        do_verify(a)
    else:
        do_plan(a)


if __name__ == "__main__":
    main()
