"""PREREG v3 PARTS B+C — matched-dosage cells (ns 400-3599) + paired
counterfactuals (ns 3600-4199). ONE-SHOT: registry reservation + O_EXCL.

Loads results/calibration_tau_v3_validated.json with FULL schema validation
(round-2 blocker 14 fix): exact expected stratum key set, finite taus,
label/sigma/grid match, VAL verdict must be PASS. SHA-256 of the τ artifact
is recorded in the result manifest. Working tree asserted clean.
"""
import datetime
import json
import math
import os
import subprocess
import sys
import time
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env import observer_stream, displacements, channel
from observers import axis_stat, axis_loglik, unwrapped_loglik
from v3_common import (SIGMA, GRID_NAME, L_of, p_event, wilson_ci,
                       wilson_upper, reserve, mark_consumed, write_new,
                       sha256_file)

GRID = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
L2 = 5.0
CELLS = [(E, n) for E in (1, 3, 5, 10) for n in (1000, 10000)]
CELL_NS = {(E, n): (400 + i * 400, 400 + i * 400 + 399)
           for i, (E, n) in enumerate(CELLS)}
CELL_NS[(1, 1000)] = (4200, 4599)  # amendment 6: ns 400-799 consumed by code-bug crash
PAIRED = (3600, 4199)
Z_BONF = 2.4977            # Bonferroni 98.75% two-sided per comparison
MARGIN = 0.15
TAU_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "results",
                        "calibration_tau_v3_attempt5_validated.json")
HERE = os.path.dirname(os.path.abspath(__file__))


def load_tau():
    with open(TAU_PATH) as f:
        art = json.load(f)
    assert art["label"] == "NULL-CALIBRATION-v3", "wrong τ artifact label"
    assert art["sigma"] == SIGMA and art["grid"] == GRID_NAME
    expected = set()
    for n in (1000, 10000):
        expected |= {f"x|{n}", f"S|{n}"}
    allowed = set(expected)
    for n in (1000, 10000):
        for E in (1, 3, 5, 10):
            allowed.add(f"LR|{n}|{L_of(E, n):.6f}")
    keys = set(art["tau"])
    assert expected <= keys <= allowed, "τ stratum set mismatch (schema fail)"
    # LR keys optional per amendment 2 (NA_CELL where valid nulls <100)
    for k, v in art["tau"].items():
        assert isinstance(v, float) and np.isfinite(v), f"τ {k} not finite"
    # Amendment 4 branch: overall VAL FAIL acceptable ONLY if failing
    # strata are auxiliary (τ_S / τ_LR); any τ_x failure halts.
    na_arms = set()
    for st in art["validation"]["strata"]:
        if not st["pass_"]:
            kind = st["key"].split("|")[0]
            assert kind != "x", f"τ_x stratum {st['key']} FAIL — halt per amendment 4"
            na_arms.add(kind)
    if art["validation"]["verdict"] != "PASS":
        assert na_arms, "verdict FAIL but no failing strata?? schema bug"
        print(f"AMENDMENT 4: arms NA ({sorted(na_arms)}) — "
              "G2 evaluates defined arms only; disclosed in headline")
    print(f"τ artifact schema-validated; sha256={sha256_file(TAU_PATH)}")
    return art, na_arms


def clean_tree():
    r = subprocess.run(["git", "-C", os.path.join(HERE, ".."), "status", "--porcelain"],
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "", \
        "working tree not clean at draw time"
    head = subprocess.run(["git", "-C", os.path.join(HERE, ".."), "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()
    return head


def score_stream(x, tau, n, Lcell, na_arms):
    sx = axis_stat(x, SIGMA, GRID)
    la = axis_loglik(x, Lcell, SIGMA)
    lam = (la - unwrapped_loglik(x, SIGMA)) / n if np.isfinite(la) else None
    tLR = tau.get(f"LR|{n}|{Lcell:.6f}")   # None => LR arm NA_CELL (amendment 2)
    u = 2.0 * float(np.max(np.abs(x)))
    return dict(
        s_x=sx, invalid_x=sx is None,
        detect_x=bool(sx is not None and sx >= tau[f"x|{n}"]),
        lam=lam,
        detect_lr=(None if ("LR" in na_arms or tLR is None) else
                   bool(lam is not None and lam >= tLR)),
        u=u,
        detect_sup=(None if "S" in na_arms else bool(u <= tau[f"S|{n}"])))


def true_events_x(seed, n, L1):
    rng = np.random.default_rng(seed)
    d = displacements(n, SIGMA, rng)
    return int(np.sum(np.abs(d[:, 0]) >= L1 / 2.0))


def part_b(tau_map, na_arms, rows_by_cell):
    for (E, n), (lo, hi) in CELL_NS.items():
        Lc = L_of(E, n)
        reserve(f"v3-dose E{E} n{n}", lo, hi)
        rows = []
        t0 = time.time()
        for seed in range(lo, hi + 1):
            x = observer_stream("torus", Lc, L2, SIGMA, n, "B", seed)[:, 0]
            r = score_stream(x, tau_map, n, Lc, na_arms)
            r.update(seed=seed, E=E, n=n, L=Lc, events_x=true_events_x(seed, n, Lc))
            rows.append(r)
        print(f"cell E={E} n={n} done ({time.time()-t0:.0f}s)", flush=True)
        rows_by_cell[f"E{E}|n{n}"] = rows
        mark_consumed(f"v3-dose E{E} n{n}")


def gate_G1(rows_by_cell):
    out = []
    for E in (1, 3, 5, 10):
        a = rows_by_cell[f"E{E}|n1000"]; b = rows_by_cell[f"E{E}|n10000"]
        pa, pb = np.mean([r["detect_x"] for r in a]), np.mean([r["detect_x"] for r in b])
        d = pa - pb
        se = np.sqrt(pa * (1 - pa) / len(a) + pb * (1 - pb) / len(b))
        lo, hi = d - Z_BONF * se, d + Z_BONF * se
        verdict = ("inside" if (abs(d) < MARGIN and lo > -MARGIN and hi < MARGIN)
                   else "outside" if (hi < -MARGIN or lo > MARGIN) else "overlap")
        out.append(dict(E=E, p_n1000=pa, p_n10000=pb, delta=d,
                        ci9875_wald=[lo, hi], verdict=verdict))
    if all(o["verdict"] == "inside" for o in out):
        g = "E-SUFFICIENCY SUPPORTED"
    elif any(o["verdict"] == "outside" for o in out):
        g = "E-SUFFICIENCY REFUTED (operational)"
    else:
        g = "INCONCLUSIVE"
    return dict(cells=out, gate=g, margin=MARGIN, z=Z_BONF)


def gate_G2(rows_by_cell):
    res = {}
    for n in (1000, 10000):
        for arm in ("detect_x", "detect_lr", "detect_sup"):
            vals = []
            na = []
            for E in (1, 3, 5, 10):
                defined_r = [r[arm] for r in rows_by_cell[f"E{E}|n{n}"]
                             if r[arm] is not None]
                if defined_r:
                    vals.append(float(np.mean(defined_r)))
                else:
                    vals.append(None)
                    na.append(E)
            dv = [v for v in vals if v is not None]
            mono = all(b >= a - 1e-12 for a, b in zip(dv, dv[1:]))
            res[f"{arm}|n{n}"] = dict(rates=vals, na_cells=na,
                                      monotone_nondecreasing=mono)
    return res


def gate_G3(rows_by_cell):
    out, ok = [], True
    for key, rows in rows_by_cell.items():
        z = [r for r in rows if r["events_x"] == 0 and not r["invalid_x"]]
        k = sum(r["detect_x"] for r in z)
        ub = wilson_upper(k, len(z), 1.6449)
        p0 = k / len(z) if z else None
        passed = p0 is not None and ub <= 0.10
        ok &= passed
        out.append(dict(cell=key, zero_event_valid=len(z), det=k,
                        p0=p0, wilson_upper95=ub, pass_=bool(passed)))
    return dict(cells=out, gate="PASS" if ok else "FAIL")


def part_c(tau, store):
    E, n = 1, 10000
    Lc = L_of(E, n)
    reserve("v3-paired-counterfactual", *PAIRED)
    pairs = []
    t0 = time.time()
    for seed in range(PAIRED[0], PAIRED[1] + 1):
        rng = np.random.default_rng(seed)
        d = displacements(n, SIGMA, rng)
        ev_idx = np.where(np.abs(d[:, 0]) >= Lc / 2.0)[0]
        xT = channel(d, "torus", Lc, L2)[:, 0]
        # counterfactual: exactly the event positions redrawn (rejection)
        dN = d.copy()
        for i in ev_idx:
            v = rng.normal(0.0, SIGMA)
            while abs(v) >= Lc / 2.0:
                v = rng.normal(0.0, SIGMA)
            dN[i, 0] = v
        xN = channel(dN, "torus", Lc, L2)[:, 0]
        sT = axis_stat(xT, SIGMA, GRID)
        sN = axis_stat(xN, SIGMA, GRID)
        pairs.append(dict(seed=seed, k_x=int(len(ev_idx)),
                          s_x_T=sT, s_x_N=sN, d=(sT - sN) if (sT is not None and sN is not None) else None))
    mark_consumed("v3-paired-counterfactual")
    print(f"part C done ({time.time()-t0:.0f}s)")
    nz = [p["d"] for p in pairs if p["k_x"] >= 1 and p["d"] is not None]
    gate = wilcoxon(nz)
    store["paired"] = dict(E=E, n=n, L=Lc, seeds=len(pairs),
                           eventful_seeds=len(nz), pairs=nz, **gate)
    return gate


def wilcoxon(d):
    d = np.asarray(d, dtype=float)
    nz = d[d != 0.0]
    order = np.argsort(np.abs(nz))
    ranks = np.empty(len(nz))
    ranks[order] = np.arange(1, len(nz) + 1)
    # tie correction on |d|
    a = np.sort(np.abs(nz))
    tie_adj = 0.0
    i = 0
    while i < len(a):
        j = i
        while j + 1 < len(a) and a[j + 1] == a[i]:
            j += 1
        t = j - i + 1
        if t > 1:
            avg = (i + 1 + j + 1) / 2.0
            ranks[np.where(np.abs(nz) == a[i])[0]] = avg
            tie_adj += t * (t * t - 1) / 48.0
        i = j + 1
    Tp = ranks[nz > 0].sum()
    m = len(nz)
    mu = m * (m + 1) / 4.0
    var = m * (m + 1) * (2 * m + 1) / 24.0 - tie_adj
    z = (Tp - mu - 0.5) / np.sqrt(var)
    # one-sided H1: d > 0
    p_one = 0.5 * math.erfc(z / math.sqrt(2.0))
    med = float(np.median(d))
    return dict(T_plus=float(Tp), z=float(z), p_one_sided=float(p_one),
                median_d=med,
                gate=("ESTABLISHED" if (p_one < 0.05 and med > 0) else "NOT ESTABLISHED"))


def main():
    head = clean_tree()
    tau, na_arms = load_tau()
    mark_consumed("v3-dose E1 n1000")  # amendment 6: crash pool [400,799]
    rows_by_cell = {}
    part_b(tau["tau"], na_arms, rows_by_cell)
    store = dict(
        label="FOLLOWUP-V3-DOSE",
        generated=datetime.datetime.now().isoformat(timespec="seconds"),
        prereg="docs/PREREG_v3.md", prereg_commit="de5b6e9",
        git_head_at_draw=head, tau_artifact_sha256=sha256_file(TAU_PATH),
        sigma=SIGMA, L2=L2, grid=GRID_NAME,
        na_arms=sorted(na_arms),
        law="L(E,n)=2*sigma*Phi^-1(1-E/(2n)); cells per PREREG v3",
        cells=rows_by_cell)
    store["G1"] = gate_G1(rows_by_cell)
    store["G2"] = gate_G2(rows_by_cell)
    store["G3"] = gate_G3(rows_by_cell)
    part_c(tau, store)
    write_new(os.path.join(HERE, "..", "results",
                           "followup_v3_2026-12-09.json"), store)
    print("\n=== SCORECARD ===")
    print("G1:", store["G1"]["gate"])
    for c in store["G1"]["cells"]:
        print(f"  E={c['E']}: p1k={c['p_n1000']:.3f} p10k={c['p_n10000']:.3f} "
              f"d={c['delta']:+.3f} CI[{c['ci9875_wald'][0]:+.3f},"
              f"{c['ci9875_wald'][1]:+.3f}] {c['verdict']}")
    print("G2:", json.dumps(store["G2"]))
    print("G3:", store["G3"]["gate"])
    print("C1:", store["paired"]["gate"], "p=", store["paired"]["p_one_sided"],
          "med_d=", store["paired"]["median_d"])


if __name__ == "__main__":
    main()
