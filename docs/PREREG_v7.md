# PREREG_v7 — Composite sensor promotion (FROZEN 2026-12-26)

**Status:** FROZEN. Folded as amendments from the pre-lock external review of
PREREG_v6 DRAFT (docs/reviews/chatgpt-review-prereg-v6-2026-12-26.md,
verdict BLOCKER-pending-amendments). Supersedes docs/PREREG_v6.md (DRAFT,
never frozen, no namespaces reserved). Gate IDs **G7A-G7D** to avoid
collision with the v6.1 equivalence battery's G6A-G6D (@1389269).
Ledger corrections applied first: docs/LEDGER_CORRECTION_2026-12-26.md.

## Hypothesis and claim ceiling

**H7:** the composite sensor C = O5 v (O1 ^ O2) provides *incremental
detection sensitivity* over the registered O5 sensor while holding a
plane-null false-positive ceiling alpha_C <= 6.5% (one-sided exact, 95%).

**Claim ceiling (review finding A3, adopted):** equal-alpha strict
dominance is NOT claimable and NOT tested. For continuous statistics and a
strictly nested rule, strict improvement at exactly equal alpha has measure
zero (the null-window {O5 fails, O1^O2 passes} must have exactly zero mass
under the null yet positive mass under alternatives). v5's O1/O5 taus sit
at empirical 5% quantiles, so the nested window has ~1.3-2.6% null mass at
plane by construction. The promotion claim is therefore: **validated
alpha ceiling + significant strictly-positive incremental detection in
primary cells**, with bounded_uniform cells cited as evidence that where
O5 is already saturated C adds nothing (no mechanism-specificity claim).

## Rule and thresholds

C-hit per stream x (seeded, n): h5 OR (h1 AND h2) where
- h1: u = 2*max|x| <= tau1(n)
- h2: S2 defined AND S2 >= tau2(n)   (S2 = registered O2 axis statistic)
- h5: S5 defined AND S5 >= tau5(n)   (S5 = registered O5 gap statistic)

Taus: the frozen v5-attempt2 validated artifact
(results/calibration_tau_v5_attempt2_validated.json, sha256 recorded at
run time). E-invariance across E in {1,3,5,10} re-asserted at load (already
established structurally); for E in {2, 2.5, 3.25, 4} taus inherit per-n
from the E3 keys (frozen resolver, no re-calibration).

## Compute layer (stat-only warp, fail-closed)

Streams numpy-exact (warp_cm.gen_group). S2/S5/Lhat via warp GPU kernels
(warp_cm.warp_group, GRID40+GRIDC=440 candidates + per-row refine, tie
rules identical to the registered numpy path); u from numpy maxabs.
**Inline fidelity gate before any draw:** warp_cm --mode verify against the
v5 registered dose artifact rows (atol 1e-9, expect_rows = full v5 dose
row count); a FAIL or missing gate aborts before any namespace is touched.
Raw per-row stats stored for every stream so all decisions are replayable
without re-generation.

## Gate G7A — plane-null alpha ceiling (confirmatory)

Fresh plane VAL streams, 20,000 per n (VAL7 ns 1,308,000-1,347,999;
n1000 first then n10000). One-sided exact binomial per n:
H0: alpha_C(n) >= 0.065 vs H1: < 0.065, alpha_test = 0.05.
**Reject H0 iff C-hits <= 1242 / 20000** (P(X<=1242 | Bin(20000,0.065)) =
0.0488; at 1243 p = 0.0518 — constants computed offline with
scipy.stats.binom betainc-CDF, 2026-12-26).
**G7A PASS iff H0 rejected for BOTH n strata.** No redraw on fail; the
composite stays exploratory.
Descriptive flag (NOT a gate): C-hits < 658 flags over-conservatism
(P(X<=657 | Bin(20000,0.035)) < 0.05).
Also reported: O5 FPR on the SAME streams, and the exact two-sided 95% CI
for the increment D(n) = P(C) - P(O5) (same-stream paired count).

## Gate G7B — paired incremental promotion (confirmatory)

Grid: 5 envs x E in {1,2,3,4,5} x n in {1000,10000} = 50 cells.
8 PRIMARY cells: E in {3,4} x n in {1000,10000} x {torus, wrapped_matched}
at **reps = 1,800**. Remaining 42 cells at reps = 1,100 (reported only).
Per primary cell, k = #(C=1 AND O5=0) (the discordant increment;
#(O5=1 AND C=0) = 0 structurally by nesting):
**WIN iff k >= 30** — single constant combining effect margin (k/1800 =
1.67pp >= 1.0pp registered margin) and exact significance
(P(Bin(1800,0.01) >= 30) = 0.00571 <= 0.05/8 Bonferroni; exact Fraction,
2026-12-26).
**Integrity invariant (draw void on violation, not a science gate):**
per cell, N_C = N_O5 + k and #(O5=1 AND C=0) = 0.
**C_PROMOTED iff G7A PASS AND >= 6/8 primary cells win AND at least one
win in each (env, n) primary combination.** Exact two-sided McNemar
(k, 0) reported as secondary descriptive only (identical ordering under
nesting; anti-concordance clause of PREREG_v6 retired as uninformative).

## Gate G7C — trap controls (descriptive, NOT a gate)

PREREG_v6's bounded_uniform Wilson<=0.50 gate is WITHDRAWN before freezing:
v5 registered data show O5 = 1.000 in ALL BU cells (and C = 1.000), so the
gate could never pass and was a wiring test, not science (review A4).
Replaced by pre-registered descriptive reporting on the confirmatory grid:
absolute C and O5 rates + increment delta_trap for bounded_uniform and
trunc_gauss. Pre-registered expectations (replayed from v5 registered dose
rows, frozen taus): BU O5 = C = 1.000 all cells, delta_trap(BU) = 0;
trunc_gauss E3: delta_trap = +7.75pp (n1000), +19.50pp (n10000).
Deviations > 2pp in trunc_gauss increments flag a tau/transfer problem.

## Gate G7D — informative-zone frontier (descriptive)

E in {2.5, 3.25} x 5 envs x 2n at reps = 2,200. Pre-registered analytic
O1 saturation boundary E*(n) = 2n(1 - Phi(tau1(n)/(2 sigma))) =
3.04546 (n1000), 3.05281 (n10000). Predictions: O1 rate ~0 at E=3.25
(both n), partial activation at E=2.5; Battery-A's n10000 cliff at
E2.5->3.0 is boundary-consistent, the apparent n1000 discrepancy at E3.0
(100% measured vs ~90% analytic) is resolved by this cell: exact boundary
is E* = 3.045, so E3.0 is just BELOW saturation for n1000 (partial), and
Battery-A never sampled 3.0 for n10000 as a cliff — it sampled the
already-saturated regime.

## Ledger (reserved before RNG init; program-enumerated, not prose)

- CAL7-VAL: 1,308,000-1,347,999 (40,000 = 2 x 20,000).
- DOSE7: 27,400-131,999 (104,600 = 8x1,800 + 42x1,100 + 20x2,200).
- Disjoint from all registry ranges (calib contiguous through 1,307,999
  after backfill; dose ranges through 27,399; planning >= 4,000,000;
  planning high-water 4,752,255).
- One-shot discipline: reserve ALL before first draw; O_EXCL registry lock;
  clean git tree at draw; HEAD recorded; mark_consumed per cell.

## Storage, replay, hosts

Raw per-row stats (seed, u, S2, S5, Lhat, decision bits) stored for all
144,600 streams. Decision replay from stored stats + frozen taus required
to give zero flips on BOTH secondary hosts (X99 A2000, 4070Ti). Host
identity recorded (node name + SMBIOS UUID via wmic/uuid fallback).
Hash convention: sha256 over raw on-disk bytes (CRLF on Windows);
cross-host replay compares JSON data values, not text-file hashes.

## QA smoke (non-registered, wiring only)

V7_QA=1: ns 940,000/945,000, reps 25, taus from the attempt2_QA artifact
(its VAL verdict is FAIL — known historical QA-pool limitation; smoke run
exercises wiring only and is never used for inference).

## Freeze

sha256 of this file is recorded in the run artifact; the run proceeds only
with this exact text committed at a clean HEAD.

---

## AMENDMENT 1 — 2026-12-26 (post-draw, pre-adjudication): VAL key collision

Forensics (registered draw warp_v7_2026-12-26.json, sha 07665f53): the two
`cal7val` ledger rows (seeds 1,308,000-1,347,999, reserved+consumed) shared
artifact cell keys `plane|E3|n{1000,10000}` with the dose confirmatory plane
cells; later dose writes silently overwrote the VAL rows (70 cells instead
of 72). Consequence: the artifact's G7A numbers were adjudicated on the
1,100-row dose plane streams, not the 20,000/20,000 VAL streams — G7A and
the run's `final` field are VOID as stated. A second defect is disclosed:
`out["final"]` gated only on G7B, ignoring the prereg G7A PASS conjunct
(both fixed in engine/run_v7.py; original artifact left untouched).

Scope intact: dose cells unaffected (8x1800 + 42x1100 + 20x2200 verified);
G7B/G7C/G7D stand as drawn. VAL remedy: engine/run_v7_val1.py re-draws the
same reserved VAL namespace bit-identically (AMEND-3 precedent: deterministic
function of recorded seeds, zero cherry-pick; constants G7A_CEIL_K=1242 /
G7A_FLOOR_FLAG=658 frozen before any VAL outcome was ever inspected —
the overwritten 1,100-row dose-plane overlap showed 71 hits/1100, a
dose-namespace cell, never treated as VAL evidence). Companion artifact
warp_v7_val1_<date>.json carries the fidelity-gate re-run, dose-artifact
sha binding, and G7A_rederived; final promotion = G7A_rederived PASS AND
dose G7B ESTABLISHED. No new namespace consumed.
