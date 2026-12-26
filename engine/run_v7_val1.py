"""PREREG v7 AMENDMENT 1 companion: VAL7 re-derivation (docs/PREREG_v7.md).

Forensics: in the registered draw (artifact warp_v7_2026-12-26.json,
sha 07665f53), the two cal7val ledger rows shared artifact cell keys
('plane|E3|n1000', 'plane|E3|n10000') with the dose confirmatory plane
cells; the later dose writes silently overwrote the VAL rows. The 40,000
VAL streams WERE drawn from reserved, consumed seeds 1,308,000-1,347,999
but their data was lost to the key collision, so the artifact's G7A was
adjudicated on 1,100-row dose streams — invalid as stated.

Re-derivation legality (AMEND-3 precedent, established in this repo):
VAL rows are a deterministic function of the already-reserved, recorded
seed namespace; re-drawing the same seeds reproduces them bit-identically
with zero cherry-pick opportunity (G7A constants were frozen pre-draw).
No new namespace is touched; no re-reservation or re-marking needed.

Usage: V7QA=1 -> QA namespaces/artifact for wiring smoke.
Registered: python engine/run_v7_val1.py
"""
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("V7_QA", "1" if os.environ.get("V7QA") else "")

import os as _os
_os.environ.setdefault("V7_GATE_TAG", "v7val1")
import warp as wp  # noqa: E402

import run_v7 as r7  # noqa: E402  (reads V7_QA at import)
from v3_common import sha256_file, write_new, wilson_ci  # noqa: E402

QA = r7.QA
DATE = datetime.date.today().isoformat()
DOSE_ART = os.path.join(r7.RES, f"warp_v7_{'QA_' if QA else ''}{DATE}.json")


def main():
    dev = os.environ.get("V7_DEVICE", "cuda:0")
    head = "QA" if QA else r7.clean_tree()
    gp, gsha = r7.fidelity_gate(dev) if not QA else ("QA-skipped", None)
    _, tau_of = r7.load_tau()
    wp.init()

    dose = json.load(open(DOSE_ART))
    val_rows = [row for row in dose["ledger"] if row[0].startswith("cal7val")]
    assert len(val_rows) == 2 and all(hi - lo + 1 == r7.VAL_REPS
                                      for _, lo, hi in val_rows), \
        "val ledger rows missing in dose artifact"

    out = dict(
        label="WARP-V7-VAL1" + ("-QA" if QA else ""),
        prereg="docs/PREREG_v7.md (AMENDMENT 1: VAL re-derivation)",
        prereg_sha256=sha256_file(
            os.path.join(HERE, "..", "docs", "PREREG_v7.md")),
        git_head_at_run=head,
        tau_sha256=sha256_file(r7.TAU_FILE),
        dose_artifact=os.path.basename(DOSE_ART),
        dose_artifact_sha256=sha256_file(DOSE_ART),
        fidelity_gate={"artifact": os.path.basename(gp), "sha256": gsha},
        host=r7.host_id(), device=str(dev), warp=wp.__version__,
        numpy=r7.np.__version__, qa=QA, date=DATE,
        rederive_note=("bit-identical re-derivation of consumed VAL "
                       "namespace 1,308,000-1,347,999 (registered); "
                       "AMEND-3 precedent; no new seeds"),
        cells={})

    t0 = time.time()
    for nm, lo, hi in val_rows:
        n = int(nm.rsplit("n", 1)[1])
        key = f"VAL7|plane|E3|n{n}"
        raw = r7.cell_run("plane", 3, n, lo, hi - lo + 1, tau_of, dev)
        raw["ns"] = [lo, hi]
        raw["reps"] = hi - lo + 1
        out["cells"][key] = raw
        print(f"[v7val1] {key} done ({time.time()-t0:.0f}s)", flush=True)
    out["wall_s"] = round(time.time() - t0, 1)

    g7a = {}
    for n in (1000, 10000):
        e = out["cells"][f"VAL7|plane|E3|n{n}"]
        kC, k5, N = e["n_c"], e["n_o5"], e["reps"]
        d = kC - k5
        lo95, hi95 = wilson_ci(d, N, 1.96)
        g7a[f"n{n}"] = dict(
            c_hits=kC, o5_hits=k5, c_fpr=kC / N, o5_fpr=k5 / N,
            increment=d / N, increment_ci95=[lo95, hi95],
            reject_H0=kC <= r7.G7A_CEIL_K,
            floor_flag=kC < r7.G7A_FLOOR_FLAG)
    g7a["verdict"] = ("PASS" if g7a["n1000"]["reject_H0"]
                      and g7a["n10000"]["reject_H0"] else "FAIL")
    out["G7A_rederived"] = g7a

    dose_g7b = dose.get("G7B", {}).get("G7B_gate",
                                       dose.get("G7B_verdict"))
    out["combined_final"] = (
        "C_PROMOTED" if (g7a["verdict"] == "PASS"
                         and dose_g7b == "ESTABLISHED")
        else "C_NOT_PROMOTED")

    p = os.path.join(r7.RES, f"warp_v7_val1_{'QA_' if QA else ''}{DATE}.json")
    write_new(p, out)
    print(f"V7VAL1 wall={out['wall_s']}s artifact={p} "
          f"sha={sha256_file(p)[:8]}")
    print("G7A_rederived", g7a["verdict"],
          {k: (v["c_hits"], v["o5_hits"]) for k, v in g7a.items()
           if k != "verdict"})
    print("COMBINED", out["combined_final"])


if __name__ == "__main__":
    main()
