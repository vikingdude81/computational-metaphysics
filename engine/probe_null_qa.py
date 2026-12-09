"""Diagnostic probe (not registered, not selftest): is the plane-B / D3 null
behavior consistent with the calibrated tau? Namespace 800000+ (machinery QA)."""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from env import observer_stream
from observers import detection

GRID = np.exp(np.linspace(np.log(1.0), np.log(32.0), 40))
tab = json.load(open(os.path.join(os.path.dirname(__file__), "..", "results", "calibration_tau.json")))

for cls, kind in (("B", "plane"), ("D3", "torus")):
    for n in (100, 1000, 10000):
        tau = tab["tau"][f"{cls}|{n}|2.0"]
        s_all, fp = [], 0
        for s in range(800000, 800100):
            st = observer_stream(kind, 4.0, 4.0, 2.0, n, cls, s)
            s_val, status = detection(st, 2.0, GRID, tau)
            s_all.append(max(s_val) if isinstance(s_val, list) else s_val)  # v2.1 stream-max
            fp += status == "DETECT"
        print(f"{cls}/{kind} n={n:<6} tau={tau:.5f} FP={fp}/100 s_med={np.median(s_all):.5f} s_p95={np.percentile(s_all,95):.5f}")
