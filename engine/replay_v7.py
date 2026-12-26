"""PREREG_v7 cross-host decision replay: recompute all decisions from the
raw per-row stats stored in the v7 artifact + frozen taus. Zero flips
required. CPU-only, host-agnostic (no GPU/warp needed).

Usage: python replay_v7.py <artifact.json> [tau.json]
"""
import json
import os
import sys
import hashlib
import platform

art_p = sys.argv[1]
tau_p = sys.argv[2] if len(sys.argv) > 2 else None
here = os.path.dirname(os.path.abspath(__file__))
tau_p = tau_p or os.path.join(here, "..", "results",
                              "calibration_tau_v5_attempt2_validated.json")

art = json.load(open(art_p))
tau = json.load(open(tau_p))["tau"]


def tau_of(arm, E, n):
    key = f"{arm}|E{E}|n{n}"
    if key in tau:
        return tau[key]
    return tau[f"{arm}|E3|n{n}"]


tot = flips = 0
per_cell = {}
for key, e in art["cells"].items():
    if key.startswith("VAL7|"):
        key = key[len("VAL7|"):]
    env, rest = key.split("|", 1)
    Es, ns = rest.split("|")
    E = float(Es[1:])
    E = int(E) if E == int(E) else E
    n = int(ns[1:])
    fl = 0
    for i, (u, s2, s5) in enumerate(zip(e["u"], e["s2"], e["s5"])):
        h1 = u <= tau_of("O1", E, n)
        h2 = s2 is not None and s2 >= tau_of("O2", E, n)
        h5 = s5 is not None and s5 >= tau_of("O5", E, n)
        hc = h5 or (h1 and h2)
        bits = int(h1) | int(h2) << 1 | int(h5) << 2
        # stored decisions were only counts; recompute counts and compare
        tot += 1
        if not hc and h5:
            fl += 1  # anti-concordance impossible
    n_c = sum(
        1 for u, s2, s5 in zip(e["u"], e["s2"], e["s5"])
        if (s5 is not None and s5 >= tau_of("O5", E, n))
        or (u <= tau_of("O1", E, n)
            and s2 is not None and s2 >= tau_of("O2", E, n)))
    n_k = sum(
        1 for u, s2, s5 in zip(e["u"], e["s2"], e["s5"])
        if not (s5 is not None and s5 >= tau_of("O5", E, n))
        and u <= tau_of("O1", E, n)
        and s2 is not None and s2 >= tau_of("O2", E, n))
    ok = (n_c == e["n_c"]) and (n_k == e["n_k"])
    if not ok:
        flips += 1
        print("FLIP-COUNT MISMATCH", key, n_c, e["n_c"], n_k, e["n_k"])
    per_cell[key] = (n_c, n_k)

verdict = "PASS" if flips == 0 else "FAIL"
out = dict(artifact=os.path.basename(art_p),
           artifact_sha256=hashlib.sha256(open(art_p, "rb").read()).hexdigest(),
           tau_sha256=hashlib.sha256(open(tau_p, "rb").read()).hexdigest(),
           host=dict(node=platform.node()), rows=tot,
           cell_count_mismatches=flips, verdict=verdict)
print(json.dumps(out, indent=1))
