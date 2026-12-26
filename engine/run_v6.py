"""PREREG v6 COMPOSITE PROMOTION — ONE-SHOT (registry + O_EXCL + clean tree).

Gates per docs/PREREG_v6.md: G6A alpha containment on CAL6-VAL plane nulls,
G6B paired exact-McNemar promotion (C=O5 v (O1^O2) vs O5, 8 primaries,
Bonferroni), G6C bounded_uniform trap control, G6D exploratory frontier.
Stats via warp kernels (warp_cm path); streams numpy-exact.
QA mode (V6_QA=1): ns 940000+, no registry, 25 reps.
"""
import datetime
import json
import os
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import reserve, mark_consumed, write_new, sha256_file, \
    wilson_upper
from v5_common import ENVS, CELL_KEY, arm_stream, base_row_stats, mcnemar_p
from warp_cm import gen_group, warp_group

import warp as wp

QA = bool(os.environ.get("V6_QA"))
VAL_NS = 940000 if QA else 1308000
DOSE_NS = 945000 if QA else 27400
VAL_REPS = 25 if QA else 6000
CONF_REPS = 25 if QA else 1100
FRONT_REPS = 25 if QA else 2200
CONF_E = [1, 2, 3, 4, 5]
FRONT_E = [2.5, 3.25]
Z_BONF_ALPHA = 0.05 / 8
Z_WILSON = 1.6449
TRAP_MAX = 0.50
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
TAU_FILE = os.path.join(RES, "calibration_tau_v5_attempt2_QA_validated.json"
                        if QA else "calibration_tau_v5_attempt2_validated.json")
V5_REF = os.path.join(RES, "followup_v5_2026-12-11.json")
PATTERNS_C = (3, 5, 6, 7)  # C = h5 | (h1 & h2) over bits (h1,h2,h5)


def clean_tree():
    r = subprocess.run(["git", "-C", os.path.join(HERE, ".."), "status",
                        "--porcelain"], capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "", \
        "working tree not clean at draw time"
    return subprocess.run(["git", "-C", os.path.join(HERE, ".."),
                           "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()


def load_tau():
    a = json.load(open(TAU_FILE))
    assert a["validation"]["verdict"] == "PASS" or QA, "tau VAL not PASS"
    t = a["tau"]
    # E-invariance assertion on the frozen artifact (external review 12-26);
    # skipped in QA (QA taus come from tiny per-key pools, not shared nulls).
    if not QA:
      for n in (1000, 10000):
        for arm in ("O1", "O2", "O5"):
            vals = [t[f"{arm}|E{E}|n{n}"] for E in (1, 3, 5, 10)]
            assert len(set(vals)) == 1, f"tau {arm}|n{n} not E-invariant"
    def tau_of(arm, E, n):
        return t[f"{arm}|E3|n{n}"] if E not in (1, 3, 5, 10) \
            else t[f"{arm}|E{E}|n{n}"]
    return t, tau_of


def cell_hist(env, E, n, lo, reps, tau_of, dev):
    seeds = range(lo, lo + reps)
    X, ma, ll0 = gen_group(env, E, n, seeds)
    S2, S5, LH = warp_group(X, ma, ll0, dev)
    u = 2.0 * ma
    h1 = u <= tau_of("O1", E, n)
    v2 = S2 > -1e300
    v5 = S5 > -1e300
    h2 = v2 & (S2 >= tau_of("O2", E, n))
    h5 = v5 & (S5 >= tau_of("O5", E, n))
    pat = h1.astype(np.uint8) | (h2.astype(np.uint8) << 1) \
        | (h5.astype(np.uint8) << 2)
    hist = np.bincount(pat, minlength=8).tolist()
    # integrity cross-check: numpy path on the first seed of every cell
    b = base_row_stats(arm_stream(env, E, n, lo), lo)
    dn1 = bool(b["u"] <= tau_of("O1", E, n))
    dn2 = bool(b["s2"] is not None and b["s2"] >= tau_of("O2", E, n))
    dn5 = bool(b["s5"] is not None and b["s5"] >= tau_of("O5", E, n))
    dnp = int(dn1) | (int(dn2) << 1) | (int(dn5) << 2)
    assert dnp == int(pat[0]), f"numpy/warp decision mismatch {env} E{E} n{n}"
    return hist


def main():
    head = "QA" if QA else clean_tree()
    _, tau_of = load_tau()
    dev = os.environ.get("V6_DEVICE", "cuda:0")
    wp.init()
    date = datetime.date.today().isoformat()
    out = dict(label="WARP-V6" + ("-QA" if QA else ""),
               prereg="docs/PREREG_v6.md", git_head_at_draw=head,
               tau_sha256=sha256_file(TAU_FILE), v5_ref_sha256=sha256_file(V5_REF),
               device=str(dev), warp=wp.__version__, numpy=np.__version__,
               reps=dict(val=VAL_REPS, conf=CONF_REPS, front=FRONT_REPS),
               date=date, cells={}, qa=QA)

    # ---- ledger (program-enumerated; reserve ALL before any RNG init) ----
    ledger = []
    for n in (1000, 10000):
        ledger.append((f"cal6val plane E3 n{n}", "plane", 3, n, VAL_NS + (0 if n == 1000 else VAL_REPS), VAL_REPS))
    cursor = DOSE_NS
    for env in ENVS:
        for E in CONF_E + FRONT_E:
            for n in (1000, 10000):
                reps = CONF_REPS if E in CONF_E else FRONT_REPS
                ledger.append((f"v6-dose {env} E{E} n{n}", env, E, n, cursor, reps))
                cursor += reps
    if not QA:
        for nm, env, E, n, lo, reps in ledger:
            reserve(nm, lo, lo + reps - 1)
    out["ledger"] = [[nm, lo, lo + reps - 1] for nm, _, _, _, lo, reps in ledger]
    out["ns_span"] = [DOSE_NS, cursor - 1]
    t0 = time.time()
    for nm, env, E, n, lo, reps in ledger:
        key = f"{env}|{CELL_KEY(E, n)}"
        hist = cell_hist(env, E, n, lo, reps, tau_of, dev)
        entry = out["cells"].setdefault(key, {})
        entry[f"n{n}"] = dict(ns=[lo, lo + reps - 1], reps=reps, hist8=hist)
        print(f"[v6] {key} n{n} done ({time.time()-t0:.0f}s)", flush=True)
        if not QA:
            mark_consumed(nm)
    out["wall_s"] = round(time.time() - t0, 1)

    def rate_c(key, n):
        h = out["cells"][key][f"n{n}"]["hist8"]
        return sum(h[p] for p in PATTERNS_C) / out["cells"][key][f"n{n}"]["reps"]

    def rate_o5(key, n):
        e = out["cells"][key][f"n{n}"]
        h = e["hist8"]
        return (h[4] + h[5] + h[6] + h[7]) / e["reps"]

    # ---- FIT preview: C-FPR on consumed v5 plane pool (no new draws) ----
    v5 = json.load(open(V5_REF))
    fit = {}
    for n in (1000, 10000):
        tot = hits = 0
        for k, rows in v5["cells"].items():
            if k.startswith("plane") and k.endswith(f"n{n}"):
                for r in rows:
                    tot += 1
                    if r["d_O5"] or (r["d_O1"] and r["d_O2"]):
                        hits += 1
        fit[f"n{n}"] = dict(rows=tot, rate=hits / tot)
    out["g6a_fit_preview"] = fit

    # ---- G6A ----
    g6a = {}
    for n in (1000, 10000):
        r = rate_c(f"plane|E3|n{n}", n)
        g6a[f"n{n}"] = dict(fpr=r, in_band=0.035 <= r <= 0.065)
    g6a["verdict"] = "PASS" if all(v["in_band"] for v in
                                   (g6a["n1000"], g6a["n10000"])) else "FAIL"
    out["G6A"] = g6a

    # ---- G6B (promotion; only adjudicated if G6A PASS) ----
    prim = []
    for env in ("torus", "wrapped_matched"):
        for E in (3, 4):
            for n in (1000, 10000):
                key = f"{env}|{CELL_KEY(E, n)}"
                e = out["cells"][key][f"n{n}"]
                h = e["hist8"]
                b = h[3]              # C hit, O5 miss (nested: c=0 always)
                anti = 0              # C miss, O5 hit — impossible by construction
                p = mcnemar_p(b, 0)
                prim.append(dict(cell=key, n=n, E=E, reps=e["reps"],
                                 discordant_b=b, anti_c=anti,
                                 d_power=b / e["reps"], p_exact=p,
                                 win=(b > 0 and p < Z_BONF_ALPHA)))
    n_win = sum(1 for d in prim if d["win"])
    any_anti = any(d["anti_c"] > 0 for d in prim)
    g6b_verdict = ("ESTABLISHED" if (g6a["verdict"] == "PASS" and n_win >= 6
                                     and not any_anti) else "NOT_ESTABLISHED")
    out["G6B"] = dict(primaries=prim, n_win=n_win,
                      monotonicity_note="anti-concordance structurally zero "
                      "(C strictly nests O5); clause retained only as a "
                      "wiring check — see review A2", G6B_gate=g6b_verdict)

    # ---- G6C (trap control) ----
    g6c = []
    viol = 0
    for E in CONF_E:
        for n in (1000, 10000):
            key = f"bounded_uniform|{CELL_KEY(E, n)}"
            r = rate_c(key, n)
            u = wilson_upper(int(round(r * CONF_REPS)), CONF_REPS, Z_WILSON)
            ok = u <= TRAP_MAX
            viol += (not ok)
            g6c.append(dict(cell=key, rate=r, wilson_upper=u, ok=ok))
    out["G6C"] = dict(cells=g6c, violations=viol,
                      G6C_gate="PASS" if viol == 0 else "VIOLATION")

    # ---- G6D exploratory frontier ----
    g6d = {}
    for env in ENVS:
        for E in FRONT_E:
            for n in (1000, 10000):
                key = f"{env}|{CELL_KEY(E, n)}"
                g6d[key] = dict(C=round(rate_c(key, n), 4),
                                O5=round(rate_o5(key, n), 4))
    out["G6D_exploratory"] = g6d

    allp = []
    for env in ENVS:
        for E in CONF_E:
            for n in (1000, 10000):
                key = f"{env}|{CELL_KEY(E, n)}"
                allp.append((key, round(rate_c(key, n), 4),
                             round(rate_o5(key, n), 4)))
    out["confirmatory_rates"] = allp

    p = os.path.join(RES, f"warp_v6_{'QA_' if QA else ''}{date}.json")
    write_new(p, out)
    print(f"V6 wall={out['wall_s']}s artifact={p} sha={sha256_file(p)[:8]}")
    print("G6A", g6a["verdict"], {k: round(g6a[k]['fpr'], 4)
          for k in ("n1000", "n10000") if k in g6a})
    print("G6B", g6b_verdict, f"{n_win}/8 primaries")
    print("G6C", out["G6C"]["G6C_gate"], "violations:", viol)


if __name__ == "__main__":
    main()
