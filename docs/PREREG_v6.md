# PREREG_v6 — Composite-rule promotion battery (DRAFT — SUPERSEDED)

**SUPERSEDED 2026-12-26 by docs/PREREG_v7.md** after pre-lock external
review (verdict BLOCKER). This draft was never frozen and no namespaces
were reserved. See docs/reviews/chatgpt-review-prereg-v6-2026-12-26.md.


Status: DRAFT — committed before any registered draw. Registered run is
HOLD until the pre-lock review flow (ChatGPT/Gemini reviewer lanes on the
public repo) is folded as dated amendments. No seed namespace below is
reserved until this file is frozen (sha appended to § Gate ledger).

## Motivation (from planning, docs/WARP_BATTERY_2026-12-26.md)
Planning battery `warp_plan_rulepower.json` (sha 5c571844, EXPLORATORY)
found the composite rule C := O5 ∨ (O1 ∧ O2)
- in the FPR band [3.5, 6.5]% at all 10 planning cells (4.7–6.4%),
- strictly nesting O5 (paired discordance (k, 0) in every torus/WM cell),
- +0.3 to +9.3 pp power gain over O5, maximal mid-dose.
Raw unions (O1∨O2∨O5 at 7.1–8.7% FPR) are NOT candidates (≈1.6× α
inflation; external review defect list, warp-battery review 12-26).

## Observers and thresholds (frozen, no new τ)
- O1, O2, O5 and their decision rules are reused VERBATIM from the
  registered v5 path (engine/v5_common.py), with the frozen
  calibration_tau_v5_attempt2_validated.json τ's (tau sha 02fc79c4,
  validated artifact sha a66a06fd, sha-locked at load).
- C is a Boolean composite of those three registered decisions — it needs
  no τ of its own, but its realized α on the null IS a registered
  statistic and gets a fresh validation pool (G6A below).
- The v5_common.mcnemar_p exact-Fraction fix (post-v5, @f12d3c6) is the
  registered paired test; it is bit-identical at every registered v5
  discordant count, so v5 adjudications are unaffected.

## Arms / cells
Environments (all via the registered v5 stream path, x-column):
  plane (null), torus, wrapped_matched, trunc_gauss, bounded_uniform.
Cells: n ∈ {1000, 10000}; E ∈ {1, 2, 3, 4, 5} for the confirmatory grid,
plus E ∈ {2.5, 3.25} exploratory frontier rows (Battery A found the
informative band E2.5–3.25).
Reps: 1100 per (env, E, n) confirmatory cell (5×10×2 = 100 cells,
110,000 rows); frontier rows 2200 reps (5×2×2 = 20 cells, 44,000 rows).
Seed ledger is enumerated PROGRAMMATICALLY as arms×cells×reps in the
harness (no hand-written counts); blocks contiguous, reserved atomically
before any RNG init.

## Seed namespaces (fresh, nonoverlapping; all historical ranges per
results/seed_registry.json; planning 4,000,000–4,656,255 consumed)
- CAL6-VAL: 1,308,000–1,323,999 (plane nulls, 6000 reps per n; FIT-side
  α preview is re-derived deterministically from the already-consumed v5
  FIT pool — no new draws per AMEND-3 re-derive rule).
- DOSE6: 27,400–171,399 (confirmatory + frontier rows; exact bounds set
  by the program-enumerated ledger at reserve time).
Namespaces are reserved with the locked registry (O_EXCL, @f12d3c6).

## Gates
G6A — α containment (VAL): realized FPR of C on CAL6-VAL plane nulls
falls in [3.5%, 6.5%] at each n. FAIL ⇒ C is demoted to EXPLORATORY for
this version; NO promotion claim may be made; no redrawing of VAL6.
G6B — promotion (primary): for each hot cell {E3, E4} × {n1000, n10000}
on torus AND wrapped_matched: paired McNemar (C vs O5, exact two-sided,
Bonferroni over the 8 primary comparisons, α=0.05) with power(C) >
power(O5) and significant positive discordance. ESTABLISHED iff ≥ 6/8
primary cells win with p < 0.05/8 and zero anti-concordant rows anywhere
in the confirmatory grid (any anti-concordance ⇒ NOT ESTABLISHED — C
must be shown monotone on real streams, not just by construction).
G6C — control sanity: C's bounded_uniform trap rate ≤ 0.50 per cell
(one-sided Wilson, same bar as G5D). Violation ⇒ erratum + promotion
void (support-trap leakage through O1∧O2).
G6D — exploratory: C power on E2.5/3.25 frontier rows; O1 saturation
cliff confirmation; descriptive only.

## Fidelity / provenance
- Warp (5090) may run DOSE6/CAL6 stat layers ONLY with a PASS fidelity
  artifact for that host on record (fail-closed gate @f12d3c6); streams
  stay numpy arm_stream-exact. Any new GPU host re-runs --mode verify
  first.
- Artifact manifest records per-host python/numpy/scipy/warp versions,
  τ-file sha, registry file sha, and the commit SHA of the full runner
  stack; per-row (seed, u1, s2, s5, valid) raw stats stored so any rule
  of the family re-derives without new draws.
- QA mode (V6_QA=1) end-to-end on QA namespaces before any real reserve;
  QA artifacts committed; VAL band gates expected to fail in QA.

## Claim ceiling (contractual)
Promotion is a statement about equal-α statistical dominance of one
decision rule over another on simulated wrapped-vs-unwrapped streams. It
licenses no claim about God, transcendent reality, or the metaphysical
read of "form sensing"; exact observational equivalences keep BF=1.
A v6 PASS establishes the composite as a confirmatory observer class for
future lanes; a FAIL/NONEST is reported verbatim either way.

## Replication
X99 + 4070Ti legs via fleet board after hub draw; numerically
reproducible within atol 1e-12 (never "bit-identical" wording);
replicator takes seed ranges from artifact rows.
