# Registered run results — PREREG v2.1 (drawn 2026-12-08, one draw, seeds 200–219)

Artifact: `results/registered_2026-12-08.json` (manifest: git `57a68ae`, τ table sha pinned,
numpy/scipy/python versions recorded). τ table: `results/calibration_tau.json` (frozen pre-draw).
Scoring below is verbatim against PREREG_v2_AMENDMENT.md §4 + §7.3.

## Gate scorecard

| Gate | Result | Verdict |
|---|---|---|
| H1 condition side (σ/L ≥ 0.15: errBx ≤ 5% in ≥90% strata; detBx ≥ 18/20 where σ/L ≥ 0.25) | 14/14 strata ≤5%; all σ/L≥0.25 strata 20/20 | **PASS** |
| H1 expected-fail side (σ/L ≤ 0.125: detBx ≤ 2/20 AND errBx ≥ 10%, every stratum) | L1=16 n=1000: 1/20, 14.5% ✓ · L1=16 n=10000: **3/20, 2.3%** ✗ · L1=24 n=1000: 1/20, 43% ✓ · L1=24 n=10000: **3/20**, 34.7% ✗(det only) | **FAIL as stated** (see §Law below) |
| H2 (C recovery ≤5% σ/L≤0.5 cells; y-id invariant, KS p ≥ 0.05) | 14/14; min KS p = 1.0 | **PASS** |
| H3 (exact equiv + KS ≥19/20 + sens ≥18/20 + sep 20/20-style + decisive) | exact=True; 20/20; 20/20; 20/20 + 20/20; 20/20 DECISIVE | **PASS (all 6)** |
| H4a (plane null FP ≤ 2/20 per stratum) | n=1000: 2/20 ✓ · n=10000: **5/20** (p=0.0026 at nominal 5%) | **FAIL at n=10000** |
| H4b (D1 axis err ≥ 20%) | 50.8% | **PASS** |
| H4b′ domain shadow (radius err ≤ 10% median on D1/D2) | D1: 7.1% ✓ · D2: **10.8%** | **MARGINAL FAIL** (D2, 0.8pp) |
| H4c (D3 det ≤ 2/20; radius NOT recovered > 50%) | 2/20; 136% | **PASS** |
| Controls (no gate) | all 20/20 detect; MLE err ~3e-4; maxabs ~6e-4 | recorded |

## Principal finding — the wrap-event law supersedes the σ/L classification

The two H1 expected-fail violations and the boundary cell fall on a single quantitative curve.
Expected observed wrap events **E = n·2Φ(−L/2σ)** vs registered x-axis detection:

| L1 (σ=2) | n | E_wrap | detBx | med errBx |
|---|---|---|---|---|
| 4–8 | 1000/10000 | 45–3170 | 20/20 | ≤0.14% |
| 12 | 1000 | 2.7 | 11/20 | 2.3% |
| 12 | 10000 | 27 | 20/20 | 0.12% |
| 16 | 1000 | 0.063 | 1/20 | 14.5% |
| 16 | 10000 | 0.63 | 3/20 | 2.3% |
| 24 | 1000 | 2e-6 | 1/20 | 43% |
| 24 | 10000 | 2e-5 | 3/20 | 34.7% |

- The pre-registered **boundary-cell prediction** (§7.3: L1=12 marginal at n=1000, detected at
  n=10000 — a prospective test of the §7.2 wrap-event law) is **CONFIRMED** (11/20 → 20/20).
- §7.3's σ/L ≤ 0.125 *class* gate is **n-blind and wrong as a class**: at n=10000, L1=16 has
  E≈0.6 wrap events and shows exactly marginal detectability (3/20, and 2.3% median error —
  when a wrap event occurs it is fully identifying; when none occurs, nothing is). The correct
  boundary variable is (n, L) through E, not σ/L. This is the §7.2 law beating the §7.3
  coarse encoding of it — registered in the same amendment, tested by the same draw.
- L1=24 detections (3/20 at n=10000, E≈2e-5) carry no identification (34.7% median error) and
  match the τ-noise level of the plane null in the same stratum (5/20) — they are false
  positives, consistent with the H4a failure below.

## Statistical finding — τ at n=10000 is not a nominal-5% test under the max statistic

Plane-null FPs: 2/20 (n=1000) vs **5/20** (n=10000); QA probe (namespace 800000, 100/stratum)
had seen 4–8/100. At R=500 calibration replicates the 95th percentile of the two-axis max
statistic is under-estimated at n=10000 (heavy shallow tail). Consequence, per protocol
(no post-hoc threshold edits): any registered statement at n=10000 involving detection counts
(L1=24 EF cell, L1=16 n=10000 cell) is **inherited-caveat**; recovery-error conclusions
(errBx medians) are unaffected. Action (new frozen calibration, seeds ≥ 901000, R ≥ 5000)
is scheduled before any future n=10000 registered claim.

> **Closed post-draw 2026-12-08 (v2.2 follow-up):** recalibration attempt 2
> (namespace ≥902000, R=2000/8000/5000) passed the QA1 split-half gate 15/15;
> the registered Part B retry (seeds 300–319) gave plane FP 1/20 and 0/20, and
> **0/20** detections at L1=16 n=10000 under the clean τ — the v2.1 n=10000
> detection counts are confirmed τ-tail artifacts. See
> `docs/RESULTS_v2_2_2026-12-08.md`. v2.1 scorecard itself is unaltered.

## Disclosures

1. Seeds 100–119 VOID draw and three script crashes (all before artifact; fixed via
   QA-namespace smoke) — see PREREG_v2_AMENDMENT §7 and commits `be0fa9f`, `57a68ae`.
2. §7.4 required the 4070Ti selftest mirror before the draw; it was **not run** before this
   draw (local 12/12 only). Deviation from own frozen verification step; results unaffected
   mechanically (same seeds/numpy give deterministic streams; mirror run on the artifact
   script now pending, results recorded when done). **Closed post-draw 2026-12-08:** mirror
   synced to `88d2ca4` on the 4070Ti and selftest v2.1 passed **12/12** there.
3. Grid-boundary artifact: at L1=1.0 med errBx = 0.000 exactly because GRID starts at 1.0 =
   true L (argmax pin). Coarse-end "identification" at L1∈{1,2} is genuine in statistic s
   (s≈1.6 nats/sample per boundary map) but the error figures there are partly a grid artifact.
4. H4b′ D2 shadow failure is 10.8% vs 10% gate (R=20 radius-adversary median); borderline,
   not re-gated post hoc.

## Verdict labels (frozen language)

CONFIRMED: H3 (hidden-identification equivalence, full battery), H2 (observer-D class-C
invariance), H1 condition side, H4b, H4c, and — as the registered prospective test — the
**wrap-event boundary law** E = n·2Φ(−L/2σ) as the identifiability variable.
REFUTED-AS-STATED: σ/L-class expected-fail encoding at n=10000; τ_B,n=10000 nominal-5% soundness.
OPEN: whether L1=16@n=10000 detections are event-driven identification (E≈0.6, 2.3% error
suggests yes when they occur) vs τ-tail noise — resolvable only with recalibrated τ and a
fresh seed namespace.
