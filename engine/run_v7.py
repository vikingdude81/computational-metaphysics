"""PREREG v7 COMPOSITE PROMOTION — ONE-SHOT (docs/PREREG_v7.md).

Frozen design: G7A plane-null alpha ceiling (20k VAL per n, reject
H0: alpha_C>=0.065 iff C-hits<=1242), G7B paired incremental promotion
(8 primaries @1800, win iff k=#(C=1,O5=0)>=30; >=6/8 + per-(env,n)
coverage), G7C descriptive trap controls, G7D descriptive frontier.
C-hit = h5 OR (h1 AND h2) — boolean over decision bits, NOT a pattern
list (the superseded run_v6.py PATTERNS_C=(3,5,6,7) omitted pattern 4;
caught pre-freeze 2026-12-26).

Fidelity gate (warp_cm --mode verify) runs inline BEFORE any namespace is
reserved; abort on FAIL. QA smoke: V7_QA=1 -> ns 940000/945000, 25 reps,
attempt2_QA taus (known FAIL VAL verdict; wiring check only).
"""
import datetime
import json
import os
import platform
import subprocess
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from v3_common import reserve, mark_consumed, write_new, sha256_file, \
    wilson_ci
from v5_common import ENVS, CELL_KEY, arm_stream, base_row_stats, mcnemar_p
from warp_cm import gen_group, warp_group

import warp as wp

QA = bool(os.environ.get("V7_QA"))
VAL_NS = 940000 if QA else 1308000
DOSE_NS = 945000 if QA else 27400
VAL_REPS = 25 if QA else 20000
PRIMARY_REPS = 25 if QA else 1800
CONF_REPS = 25 if QA else 1100
FRONT_REPS = 25 if QA else 2200
CONF_E = [1, 2, 3, 4, 5]
FRONT_E = [2.5, 3.25]
PRIMARY = [(env, E, n) for env in ("torus", "wrapped_matched")
           for E in (3, 4) for n in (1000, 10000)]
G7A_CEIL_K = 1242          # reject H0(alpha>=0.065) iff C-hits <= this @20000
G7A_FLOOR_FLAG = 658       # descriptive over-conservatism flag
G7B_WIN_K = 30             # exact P(Bin(1800,0.01)>=30)=0.00571 <= .05/8
TRUNC_EXPECT = {("trunc_gauss", 3, 1000): 0.0775,
                ("trunc_gauss", 3, 10000): 0.1950}
O1_SAT_E = {1000: 3.04546, 10000: 3.05281}
VERIFY_ROWS = 16000
RES = os.path.join(HERE, "..", "results")
TAU_FILE = os.path.join(
    RES, "calibration_tau_v5_attempt2_QA_validated.json" if QA
    else "calibration_tau_v5_attempt2_validated.json")
V5_REF = os.path.join(RES, "followup_v5_2026-12-11.json")


def clean_tree():
    repo = os.path.join(HERE, "..")
    r = subprocess.run(["git", "-C", repo, "status", "--porcelain"],
                       capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.strip() == "", \
        "working tree not clean at draw time"
    return subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()


def host_id():
    node = platform.node()
    try:
        r = subprocess.run(["wmic", "csproduct", "get", "uuid"],
                           capture_output=True, text=True, timeout=15)
        lines = [l.strip() for l in r.stdout.splitlines()
                 if l.strip() and l.strip().lower() != "uuid"]
        uu = lines[0] if lines else f"node:{node}"
    except Exception:
        import uuid
        uu = f"mac:{uuid.getnode()}"
    return {"node": node, "uuid": uu}


def fidelity_gate(dev):
    """Registered-row fidelity verify; returns (artifact path, sha)."""
    gp = os.path.join(RES, f"warp_fidelity_"
                          f"{os.environ.get('V7_GATE_TAG', 'v7pre')}_"
                          f"{datetime.date.today().isoformat()}.json")
    # gate evidence is NOT a one-shot dose artifact: re-runs overwrite it
    if os.path.exists(gp):
        os.remove(gp)
    r = subprocess.run(
        [sys.executable, os.path.join(HERE, "warp_cm.py"), "--mode",
         "verify", "--device", str(dev), "--limit", "400",
         "--expect-rows", str(VERIFY_ROWS),
         "--tag", os.environ.get("V7_GATE_TAG", "v7pre")],
        capture_output=True, text=True)
    print(r.stdout[-500:], r.stderr[-300:], flush=True)
    if r.returncode != 0:
        raise SystemExit("FIDELITY GATE FAIL/absent — aborting before "
                         "any reserve (fail-closed, PREREG_v7)")
    g = json.load(open(gp))
    assert g["verdict"] == "PASS"
    return gp, sha256_file(gp)


def load_tau():
    a = json.load(open(TAU_FILE))
    if not QA:
        assert a["validation"]["verdict"] == "PASS", "tau VAL not PASS"
    t = a["tau"]
    if not QA:
        for n in (1000, 10000):
            for arm in ("O1", "O2", "O5"):
                vals = [t[f"{arm}|E{E}|n{n}"] for E in (1, 3, 5, 10)]
                assert len(set(vals)) == 1, f"tau {arm}|n{n} not E-invariant"

    def tau_of(arm, E, n):
        return (t[f"{arm}|E3|n{n}"] if E not in (1, 3, 5, 10)
                else t[f"{arm}|E{E}|n{n}"])
    return t, tau_of


def decisions(u, S2, S5, tau_of, E, n):
    h1 = u <= tau_of("O1", E, n)
    v2 = S2 > -1e300
    v5 = S5 > -1e300
    h2 = v2 & (S2 >= tau_of("O2", E, n))
    h5 = v5 & (S5 >= tau_of("O5", E, n))
    hc = h5 | (h1 & h2)                      # composite, boolean (no list)
    return h1, h2, h5, hc


def cell_run(env, E, n, lo, reps, tau_of, dev):
    seeds = range(lo, lo + reps)
    X, ma, ll0 = gen_group(env, E, n, seeds)
    S2, S5, LH = warp_group(X, ma, ll0, dev)
    u = 2.0 * ma
    h1, h2, h5, hc = decisions(u, S2, S5, tau_of, E, n)
    # integrity cross-check: registered numpy path on first seed of cell
    b = base_row_stats(arm_stream(env, E, n, lo), lo)
    dn1 = bool(b["u"] <= tau_of("O1", E, n))
    dn2 = bool(b["s2"] is not None and b["s2"] >= tau_of("O2", E, n))
    dn5 = bool(b["s5"] is not None and b["s5"] >= tau_of("O5", E, n))
    assert (dn1, dn2, dn5, dn5 or (dn1 and dn2)) == \
        (bool(h1[0]), bool(h2[0]), bool(h5[0]), bool(hc[0])), \
        f"numpy/warp decision mismatch {env} E{E} n{n}"
    raw = {
        "u": [float(x) for x in u],
        "s2": [None if x < -1e299 else float(x) for x in S2],
        "s5": [None if x < -1e299 else float(x) for x in S5],
        "lhat": [None if x < -1e299 else float(x) for x in LH],
        "n_o1": int(h1.sum()), "n_o2": int(h2.sum()),
        "n_o5": int(h5.sum()), "n_c": int(hc.sum()),
        "n_k": int((hc & ~h5).sum()),      # C=1, O5=0
        "n_anti": int((h5 & ~hc).sum()),   # structurally 0; void if not
    }
    assert raw["n_anti"] == 0, "integrity invariant violated (draw void)"
    assert raw["n_c"] == raw["n_o5"] + raw["n_k"], "nesting invariant"
    return raw


def main():
    dev = os.environ.get("V7_DEVICE", "cuda:0")
    head = "QA" if QA else clean_tree()
    gp, gsha = fidelity_gate(dev) if not QA else ("QA-skipped", None)
    _, tau_of = load_tau()
    wp.init()
    date = datetime.date.today().isoformat()
    prereg = os.path.join(HERE, "..", "docs", "PREREG_v7.md")
    out = dict(label="WARP-V7" + ("-QA" if QA else ""),
               prereg="docs/PREREG_v7.md",
               prereg_sha256=sha256_file(prereg),
               git_head_at_draw=head,
               tau_sha256=sha256_file(TAU_FILE),
               v5_ref_sha256=sha256_file(V5_REF),
               fidelity_gate={"artifact": os.path.basename(gp),
                              "sha256": gsha},
               host=host_id(), device=str(dev), warp=wp.__version__,
               numpy=np.__version__, qa=QA, date=date,
               consts=dict(VAL_REPS=VAL_REPS, PRIMARY_REPS=PRIMARY_REPS,
                           CONF_REPS=CONF_REPS, FRONT_REPS=FRONT_REPS,
                           G7A_CEIL_K=G7A_CEIL_K,
                           G7A_FLOOR_FLAG=G7A_FLOOR_FLAG,
                           G7B_WIN_K=G7B_WIN_K),
               cells={})

    # ---- ledger: program-enumerated; reserve ALL before any draw ----
    ledger = []
    vcur = VAL_NS
    for n in (1000, 10000):
        ledger.append((f"cal7val plane E3 n{n}", "plane", 3, n, vcur,
                       VAL_REPS))
        vcur += VAL_REPS
    dcur = DOSE_NS
    for env in ENVS:
        for E in CONF_E:
            for n in (1000, 10000):
                reps = PRIMARY_REPS if (env, E, n) in PRIMARY else CONF_REPS
                ledger.append((f"v7-dose {env} E{E} n{n}", env, E, n,
                               dcur, reps))
                dcur += reps
    for env in ENVS:
        for E in FRONT_E:
            for n in (1000, 10000):
                ledger.append((f"v7-front {env} E{E} n{n}", env, E, n,
                               dcur, FRONT_REPS))
                dcur += FRONT_REPS
    dose_span = [DOSE_NS, dcur - 1]
    dose_total = dcur - DOSE_NS
    assert dose_total == (8 * PRIMARY_REPS + 42 * CONF_REPS
                          + 20 * FRONT_REPS), "ledger arithmetic drift"
    if not QA:
        for nm, env, E, n, lo, reps in ledger:
            reserve(nm, lo, lo + reps - 1)
    out["val_span"] = [VAL_NS, VAL_NS + 2 * VAL_REPS - 1]
    out["ns_span"] = dose_span
    out["ledger"] = [[nm, lo, lo + reps - 1]
                     for nm, _, _, _, lo, reps in ledger]

    t0 = time.time()
    for nm, env, E, n, lo, reps in ledger:
        # AMENDMENT-1 (see docs/PREREG_v7.md): VAL cells share env/E/n with
        # dose confirmatory cells; without a distinct key they silently
        # overwrote each other in out["cells"].
        pref = "VAL7|" if nm.startswith("cal7val") else ""
        key = f"{pref}{env}|{CELL_KEY(E, n)}"
        raw = cell_run(env, E, n, lo, reps, tau_of, dev)
        raw["ns"] = [lo, lo + reps - 1]
        raw["reps"] = reps
        out["cells"][key] = raw
        print(f"[v7] {key} done ({time.time()-t0:.0f}s)", flush=True)
        if not QA:
            mark_consumed(nm)
    out["wall_s"] = round(time.time() - t0, 1)

    def rate(key, who):
        e = out["cells"][key]
        return e[who] / e["reps"]

    # ---- G7A ----
    g7a = {}
    for n in (1000, 10000):
        e = out["cells"][f"VAL7|plane|E3|n{n}"]
        kC, k5, N = e["n_c"], e["n_o5"], e["reps"]
        d = kC - k5
        lo95, hi95 = wilson_ci(d, N, 1.96)
        g7a[f"n{n}"] = dict(
            c_hits=kC, o5_hits=k5, c_fpr=kC / N, o5_fpr=k5 / N,
            increment=d / N, increment_ci95=[lo95, hi95],
            reject_H0=kC <= G7A_CEIL_K,
            p_value_ceiling="see prereg constants (threshold frozen)",
            floor_flag=kC < G7A_FLOOR_FLAG)
    g7a["verdict"] = ("PASS" if g7a["n1000"]["reject_H0"]
                      and g7a["n10000"]["reject_H0"] else "FAIL")
    out["G7A"] = g7a

    # ---- G7B ----
    prim, wins = [], {}
    for env, E, n in PRIMARY:
        key = f"{env}|E{E}|n{n}"
        e = out["cells"][key]
        k = e["n_k"]
        win = k >= G7B_WIN_K
        wins[key] = win
        prim.append(dict(cell=key, reps=e["reps"], k_increment=k,
                         increment_rate=k / e["reps"],
                         mcnemar_secondary_p=mcnemar_p(k, 0), win=win))
    combo = {f"{env}|n{n}": any(wins[f"{env}|E{E2}|n{n}"] for E2 in (3, 4))
             for env in ("torus", "wrapped_matched")
             for n in (1000, 10000)}
    n_win = sum(1 for d in prim if d["win"])
    cov = all(combo.values())
    g7b = ("ESTABLISHED" if g7a["verdict"] == "PASS" and n_win >= 6
           and cov else "NOT_ESTABLISHED")
    out["G7B"] = dict(primaries=prim, n_win=n_win,
                      per_env_n_coverage=combo, coverage_ok=cov,
                      G7B_gate=g7b)

    # ---- G7C (descriptive) ----
    g7c = []
    flags = []
    for env in ("bounded_uniform", "trunc_gauss"):
        for E in CONF_E:
            for n in (1000, 10000):
                key = f"{env}|{CELL_KEY(E, n)}"
                rC, r5 = rate(key, "n_c"), rate(key, "n_o5")
                g7c.append(dict(cell=key, C=round(rC, 4), O5=round(r5, 4),
                                delta=round(rC - r5, 4)))
                exp = TRUNC_EXPECT.get((env, E, n))
                if exp is not None and abs((rC - r5) - exp) > 0.02:
                    flags.append(dict(cell=key, expected_delta=exp,
                                      observed=round(rC - r5, 4)))
    out["G7C_descriptive"] = dict(cells=g7c, tau_transfer_flags=flags)

    # ---- G7D (descriptive frontier) ----
    g7d = {}
    for env in ENVS:
        for E in FRONT_E:
            for n in (1000, 10000):
                key = f"{env}|{CELL_KEY(E, n)}"
                e = out["cells"][key]
                g7d[key] = dict(O1=round(e["n_o1"] / e["reps"], 4),
                                C=round(rate(key, "n_c"), 4),
                                O5=round(rate(key, "n_o5"), 4))
    out["G7D_exploratory"] = g7d
    out["o1_saturation_boundary"] = O1_SAT_E

    out["final"] = ("C_PROMOTED" if (g7a["verdict"] == "PASS"
                                     and g7b == "ESTABLISHED")
                    else "C_NOT_PROMOTED")

    p = os.path.join(RES, f"warp_v7_{'QA_' if QA else ''}{date}.json")
    write_new(p, out)
    print(f"V7 wall={out['wall_s']}s artifact={p} "
          f"sha={sha256_file(p)[:8]}")
    print("G7A", g7a["verdict"],
          {f"n{n}": (out['cells'][f'VAL7|plane|E3|n{n}']['n_c'],
                     out['cells'][f'VAL7|plane|E3|n{n}']['reps'])
           for n in (1000, 10000)})
    print("G7B", g7b, f"{n_win}/8 primaries cov={cov}")
    print("FINAL", out["final"])


if __name__ == "__main__":
    main()
