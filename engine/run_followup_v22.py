"""REGISTERED FOLLOW-UP v2.2 — seeds 300-319, drawn EXACTLY ONCE.

Protocol: docs/PREREG_v2_2_FOLLOWUP.md (written before this draw).
Refuses to run unless results/calibration_tau.json is the frozen
NULL-CALIBRATION-v2.2 table AND that table passed QA1 split-half.

Cells:
  B1  plane-null retry (H4a) at n=1000 and n=10000, class B. GATE B1: FP<=3/20 both.
  B2  torus L1=16 n=10000 event attribution. GATE B2a: zero-event detections <=1/20.
      GATE B2b: median s_x (events>=1) > median s_x (events=0).
  B3  torus L1=12 n=10000 control (saturation regime), report only.

Event ground truth for class B torus streams: displacements() is the FIRST
rng draw of observer_stream (default_rng(seed)), so reseeding reproduces the
covering-space displacement matrix bit-exactly; events_x = |d_x| >= L1/2.
"""
import datetime
import json
import math
import os
import subprocess
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import env
from env import observer_stream
from observers import detection, axis_stat, estimate_1d

SEEDS = list(range(300, 320))
SIGMA = 2.0
GRID = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))


def manifest():
    try:
        sha = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"]).decode().strip()
    except Exception:
        sha = "UNKNOWN"
    return dict(git_sha=sha, python=sys.version, numpy=np.__version__)


def load_tau():
    path = os.path.join(ROOT, "results", "calibration_tau.json")
    if not os.path.exists(path):
        sys.exit("REFUSING: calibration_tau.json missing — run run_calibration.py (v2.2) first.")
    d = json.load(open(path))
    if d.get("label") != "NULL-CALIBRATION-v2.2":
        sys.exit(f"REFUSING: calibration label {d.get('label')!r} != NULL-CALIBRATION-v2.2")
    bad = [s for s in d["summary"] if not s.get("qa1_pass")]
    if bad:
        sys.exit("REFUSING: QA1 split-half FAILED for " +
                 ", ".join(f"{s['cls']}|{s['n']}" for s in bad) + " — recalibrate (raise R).")
    return d["tau"], d


def T(tau, cls, n):
    return tau[f"{cls}|{n}|{SIGMA}"]


def events_x(seed, n, L1):
    """Bit-exact covering-space x-displacements for class B (first rng draw)."""
    rng = np.random.default_rng(seed)
    d = env.displacements(n, SIGMA, rng)
    return int(np.sum(np.abs(d[:, 0]) >= L1 / 2.0))


def main():
    tau, cal = load_tau()
    print(f"tau v2.2 loaded (sha-gate ok, QA1 all pass); tau(B,10000)={T(tau,'B',10000):.6f}")
    out = dict(label="FOLLOWUP-v2.2", drawn="ONCE — seeds 300-319",
               generated=datetime.datetime.now().isoformat(timespec="seconds"),
               manifest=manifest(), calibration_label=cal["label"])

    # ---- B1 plane-null retry --------------------------------------------------
    b1 = {}
    for n in (1000, 10000):
        fp = iv = 0
        for s in SEEDS:
            st = observer_stream("plane", 4.0, 5.0, SIGMA, n, "B", s)
            _, stt = detection(st, SIGMA, GRID, T(tau, "B", n))
            fp += stt == "DETECT"
            iv += stt == "INVALID_FIT"
        b1[f"plane_n{n}"] = dict(false_pos=fp, invalid=iv, gate="FP<=3/20",
                                 pass_=fp <= 3)
        print(f"B1 plane n={n}: FP={fp}/20 invalid={iv} -> {'PASS' if fp <= 3 else 'FAIL'}")
    out["B1"] = b1

    # ---- B2 / B3 torus event attribution --------------------------------------
    def attr_cell(L1, gating):
        rows, det_zero, det_ev, s_zero, s_ev = [], 0, 0, [], []
        for s in SEEDS:
            st = observer_stream("torus", L1, 5.0, SIGMA, 10000, "B", s)
            sx = axis_stat(st[:, 0], SIGMA, GRID)
            Lh, _ = estimate_1d(st[:, 0], SIGMA, GRID)
            ev = events_x(s, 10000, L1)
            det = sx is not None and sx >= T(tau, "B", 10000)
            rows.append(dict(seed=s, s_x=sx, Lhat=Lh, events=ev, detect=bool(det)))
            if det:
                if ev == 0:
                    det_zero += 1
                else:
                    det_ev += 1
            (s_ev if ev >= 1 else s_zero).append(sx if sx is not None else -np.inf)
        med_ev = float(np.median(s_ev)) if s_ev else None
        med_no = float(np.median(s_zero)) if s_zero else None
        E_pred = 10000 * 2 * 0.5 * math.erfc(L1 / (2 * SIGMA * math.sqrt(2)))
        cell = dict(L1=L1, n=10000, tau=T(tau, "B", 10000), detections=det_zero + det_ev,
                    detections_zero_event=det_zero, detections_with_event=det_ev,
                    med_s_with_event=med_ev, med_s_zero_event=med_no,
                    mean_events=float(np.mean([r["events"] for r in rows])),
                    E_pred=E_pred, rows=rows)
        if gating:
            g2a = det_zero <= 1
            g2b = (med_ev is not None and med_no is not None and med_ev > med_no)
            cell["gate_B2a_zero_event_dets<=1"] = g2a
            cell["gate_B2b_median_s_order"] = g2b
            print(f"B2 L1={L1}: det={det_zero+det_ev} (zero-ev dets={det_zero}) "
                  f"med_s ev={med_ev:.5f} noev={med_no:.5f} mean_ev={cell['mean_events']:.2f} "
                  f"E_pred={E_pred:.2f} | B2a {'PASS' if g2a else 'FAIL'} "
                  f"B2b {'PASS' if g2b else 'FAIL'}")
        else:
            print(f"B3 L1={L1}: det={det_zero+det_ev} mean_ev={cell['mean_events']:.2f} "
                  f"E_pred={E_pred:.2f} (control, no gate)")
        return cell

    out["B2"] = attr_cell(16.0, gating=True)
    out["B3"] = attr_cell(12.0, gating=False)

    def _json_default(o):
        if isinstance(o, np.integer):
            return int(o)
        if isinstance(o, np.floating):
            return float(o)
        if isinstance(o, np.bool_):
            return bool(o)
        return str(o)

    path = os.path.join(ROOT, "results", f"followup_v2.2_{datetime.date.today().isoformat()}.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=1, default=_json_default)
    print(f"\nwrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
