"""EXPLORATORY PAIRED APPENDIX — zero new seeds.

Re-analyzes the COMMITTED one-shot dose artifacts (followup_v4, followup_v41)
with paired statistics (exact McNemar + paired Delta-p CIs), per the external
review's accepted correction (docs/reviews/chatgpt-review-v4-v41-2026-12-10.md).
Reads rows only; no RNG, no registry writes, no confirmatory claims.
Registered gate verdicts are NOT changed by this appendix.
"""
import os
import sys
import json
import math

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v3_common import write_new, sha256_file

HERE = os.path.dirname(os.path.abspath(__file__))
V4 = os.path.join(HERE, "..", "results", "followup_v4_2026-12-10.json")
V41 = os.path.join(HERE, "..", "results", "followup_v41_2026-12-10.json")

V4_ARMS = ["O1", "O2", "O3", "O4", "O5", "O6", "O7"]
V41_ARMS = ["O2", "O5", "O7p"]


def mcnemar(b, c):
    """Exact two-sided McNemar: binomial(b+c, 0.5) tail at min(b,c) x2."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    tail = sum(math.comb(n, i) for i in range(k + 1)) * (0.5 ** n)
    return min(1.0, 2.0 * tail)


def paired_ci(b, c, N, z=1.96):
    """Wald CI on (b-c)/N with SE = sqrt(b+c)/N (standard McNemar interval)."""
    d = (b - c) / N
    se = math.sqrt(b + c) / N
    return d, (max(-1.0, d - z * se), min(1.0, d + z * se))


def wilson(p, N, z=1.96):
    if N == 0:
        return (0.0, 1.0)
    d = 1 + z * z / N
    cc = (p + z * z / (2 * N)) / d
    h = z * math.sqrt(p * (1 - p) / N + z * z / (4 * N * N)) / d
    return (max(0.0, cc - h), min(1.0, cc + h))


def pairs_for(arms):
    return [(a, b_) for i, a in enumerate(arms) for b_ in arms[i + 1:]]


def analyse(art, arms, path):
    out = {"artifact": os.path.basename(path),
           "artifact_sha256": sha256_file(path), "cells": {}}
    for key, rows in art["cells"].items():
        N = len(rows)
        rates = {a: sum(1 for r in rows if r[f"d_{a}"]) / N for a in arms}
        cell = {"N": N, "rates": rates, "wilson": {a: wilson(rates[a], N)
                                                  for a in arms}, "pairs": {}}
        for (a, b_) in pairs_for(arms):
            both = sum(1 for r in rows if r[f"d_{a}"] and r[f"d_{b_}"])
            only_a = sum(1 for r in rows if r[f"d_{a}"] and not r[f"d_{b_}"])
            only_b = sum(1 for r in rows if r[f"d_{b_}"] and not r[f"d_{a}"])
            neither = N - both - only_a - only_b
            d, ci = paired_ci(only_b, only_a, N)  # delta = rate(b)-rate(a)
            cell["pairs"][f"{b_}-minus-{a}"] = dict(
                both=both, only_a=only_a, only_b=only_b, neither=neither,
                delta=round(d, 5), ci95=[round(x, 5) for x in ci],
                mcnemar_p=mcnemar(only_a, only_b))
        out["cells"][key] = cell
    return out


def main():
    v4 = json.load(open(V4))
    v41 = json.load(open(V41))
    # self-check: recomputed marginals must match registered rates blocks
    for art, arms in ((v4, V4_ARMS), (v41, V41_ARMS)):
        for key, rows in art["cells"].items():
            for a in arms:
                got = sum(1 for r in rows if r[f"d_{a}"]) / len(rows)
                reg = art["rates"][key][a]
                assert abs(got - reg) < 1e-12, (key, a, got, reg)
    print("self-check: recomputed marginals match registered rate blocks.")
    res = dict(
        label="PAIRED-APPENDIX-EXPLORATORY-v4-v41",
        note=("exploratory; zero new seeds; registered verdicts unchanged; "
              "Bonferroni reference alphas listed per artifact"),
        v4=analyse(v4, V4_ARMS, V4),
        v41=analyse(v41, V41_ARMS, V41))
    n_v4 = 8 * len(pairs_for(V4_ARMS))
    n_v41 = 8 * len(pairs_for(V41_ARMS))
    res["bonferroni_alpha"] = {"v4": 0.05 / n_v4, "v41": 0.05 / n_v41,
                               "n_tests": {"v4": n_v4, "v41": n_v41}}
    outp = os.path.join(HERE, "..", "results",
                        "paired_appendix_exploratory_2026-12-11.json")
    write_new(outp, res)
    # console digest: hot cells
    for nm, art, arms in (("v4", res["v4"], V4_ARMS),
                          ("v41", res["v41"], V41_ARMS)):
        for key in ("E5|n1000", "E3|n10000"):
            for pk, pv in art["cells"][key]["pairs"].items():
                if pv["mcnemar_p"] < 0.05 / (8 * len(pairs_for(arms))):
                    print(f"SIG(BONF) {nm} {key} {pk} "
                          f"d={pv['delta']:+.4f} ci={pv['ci95']} "
                          f"p={pv['mcnemar_p']:.2e}")
    print("done")


if __name__ == "__main__":
    main()
