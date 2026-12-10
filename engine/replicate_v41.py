"""v4.1 X99 verification replicator: re-execute dose cells from the
artifact's own seed ranges and compare all fields (atol 1e-12).
Usage: python replicate_v41.py <dose_artifact.json>
Reads tau artifacts from results/ (QA auto-detected from label)."""
import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import L_of
from v4_common import CELLS, base_stats, o7_features, torus_stream, Logistic

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
ART = sys.argv[1]
R = json.load(open(ART))
QA = "-QA" in R["label"]
V4_TAU = os.path.join(RES, "calibration_tau_v4_QA_validated.json" if QA
                      else "calibration_tau_v4_attempt1_validated.json")
V41_TAU = os.path.join(RES, "calibration_tau_v41_attempt1_QA_validated.json"
                       if QA else "calibration_tau_v41_attempt1_validated.json")
a4 = json.load(open(V4_TAU))
a41 = json.load(open(V41_TAU))
tau, models = {}, {}
for (E, n) in CELLS:
    key = f"E{E}|n{n}"
    tau[f"O2|{key}"] = a4["tau"][f"O2|{key}"]
    tau[f"O5|{key}"] = a4["tau"][f"O5|{key}"]
    tau[f"O7p|{key}"] = a41["tau"][f"O7p|{key}"]
for k, m in a41["o7p_models"].items():
    models[k] = Logistic(np.array(m["mu"]), np.array(m["sd"]),
                         np.array(m["w"]), m["b"])
cols = a41["cols"]

def fast_feats(x, Lc):
    ax = np.abs(x)
    return np.array([float(np.max(ax)), float(np.mean(x * x)),
                     float(np.mean(ax >= 1.0)), float(np.mean(ax >= 2.0)),
                     float(np.mean(ax >= Lc / 4.0))], dtype=float)


FLOATS = ("u", "s2", "s5", "p7p")
n_cmp = n_bad = 0
for key, rows in R["cells"].items():
    E = int(key.split("|")[0][1:])
    n = int(key.split("|")[1][1:])
    Lc = L_of(E, n)
    for i, row in enumerate(rows):
        x = torus_stream(n, Lc, row["seed"])
        b = base_stats(x, row["seed"])
        ff = fast_feats(x, Lc)
        if i == 0:
            from v4_common import o7_features
            full = o7_features(x, row["seed"], Lc, b)
            assert np.array_equal(full[cols], ff), "feat mismatch"
        p = float(models[key].predict(ff[None, :])[0])
        d2 = bool(b["s2"] is not None and b["s2"] >= tau[f"O2|{key}"])
        d5 = bool(b["s5"] is not None and b["s5"] >= tau[f"O5|{key}"])
        dp = bool(p >= tau[f"O7p|{key}"])
        for f in FLOATS:
            a, bb = row[f], (b.get(f) if f in b else p if f == "p7p" else None)
            if f == "p7p":
                bb = p
            n_cmp += 1
            if a is None or bb is None:
                n_bad += (a is not bb and not (a is None and bb is None))
            elif abs(float(a) - float(bb)) > 1e-12:
                n_bad += 1
                print("MISMATCH", key, row["seed"], f, a, bb)
        for f, v in (("d_O2", d2), ("d_O5", d5), ("d_O7p", dp)):
            n_cmp += 1
            if bool(row[f]) != v:
                n_bad += 1
                print("MISMATCH", key, row["seed"], f, row[f], v)
        n_cmp += 1
        if row["L"] != Lc:
            n_bad += 1
    print(f"cell {key} replicated", flush=True)
print(f"REPLICATION: {n_cmp} field comparisons, {n_bad} mismatches -> "
      + ("NUMERICALLY REPRODUCIBLE PASS (atol=1e-12)" if n_bad == 0
         else "NOT REPRODUCIBLE"))
