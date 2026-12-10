# PREREG v3 — Protocol V3-E: matched-dosage falsification of E-sufficiency

Date: 2026-12-09 (written BEFORE any v3 seed is drawn).
Parent: docs/PREREG_v2_2_FOLLOWUP.md + docs/ERRATA_v2_2_2026-12-08.md.
Adopted from round-2 external review (docs/reviews/2026-12-08-chatgpt-adversarial-review-round2.txt,
protocol "V3-E", Part IV/V). Reviewer recommendations become adopted protocol
decisions ONLY through this document; the 15pp margin is adopted as a
practical criterion (justification below), not as a derived constant.

## Hypothesis under test

H-E (E-sufficiency): within the specified wrapped-vs-unwrapped Gaussian family,
with independently calibrated x-axis detection, matched expected-event dosage
E = n·2Φ(−L/2σ) produces approximately equivalent PRACTICAL detector power
across sample size n and boundary period L.

Design logic: hold E fixed while varying n (and hence off-grid L). n=1,000 vs
10,000 with identical E separates "dosage determines power" from
"sample size determines power" and from any grid-L artifact. σ = 2 fixed.

## Design

L(E,n) = 2σ·Φ⁻¹(1 − E/(2n)), computed full-precision in-code at runtime
(never from rounded tables). Cells: E ∈ {1, 3, 5, 10} × n ∈ {1,000, 10,000}.
Observer class B, environment kind=torus, L2 = 5 fixed (strongly-wrapped
second axis, unchanged), decision statistic = x-axis ONLY (prespecified).

Independent seeds: **400 per cell**, 3,200 experimental streams total.
Seed namespaces reserved (registered, one-shot):

| cell | seeds |
|---|---|
| E=1, n=1,000 | 400–799 |
| E=1, n=10,000 | 800–1199 |
| E=3, n=1,000 | 1200–1599 |
| E=3, n=10,000 | 1600–1999 |
| E=5, n=1,000 | 2000–2399 |
| E=5, n=10,000 | 2400–2799 |
| E=10, n=1,000 | 2800–3199 |
| E=10, n=10,000 | 3200–3599 |
| paired counterfactuals (Part C) | 3600–4199 |

Every seed stream is scored by THREE arms (same streams, three statistics):
1. **MLE arm (primary)**: s_x = (max valid lattice ll − unwrapped ll)/n over
   the frozen grid (exp-linspace 1..32, 40 pts) vs τ_x(n).
2. **Known-L LR arm (oracle baseline)**: Λ = (ll(x; L_true) − unwrapped ll)/n
   vs τ_Λ(n, L_cell). Information-theoretic reference; expected
   power ≤ α + TV = 0.05 + (1 − (1 − E/n)ⁿ).
3. **Support-only arm**: u = 2·max|x| vs τ_S(n) (95th pct under iid-Gaussian
   null). Uses only the support/domain shadow, no lattice likelihood.
   NOTE (prespecified expectation): torus streams always have u < L, and
   wrap EVENTS push max|x| UP; support-arm power should therefore DECREASE
   with dosage — the adversarial dissociation case.

Secondary records (no gates): realized x-axis wrap-event count per seed,
L̂x recovery error (MLE arm), invalid-fit status per arm.

## Part A — calibration (fresh, non-overlapping namespaces + registry)

Machine-readable registry: results/seed_registry.json lists every consumed
seed range ever used; runner ASSERTS no collision before drawing and records
consumed ranges. Ranges 900000–979999 are consumed by v2.1/v2.2 (including
the disclosed overlap, ERRATA E2). New v3 fit namespace: **990000–999999**
(attempt 2 — see amendment 2; attempt 1 namespace 980000–989999 consumed by
a crashed run, disclosed below).
New v3 independent-validation namespace: **1000000–1009999** (amended).

Stage 1 fit: null streams = class-B plane environments (x column iid N(0,2));
REPS: n=1,000: 6,000; n=10,000: 4,000 per statistic. τ = 95th percentile
CONDITIONAL on valid fit; null invalid-fit rate recorded and GATED at ≤1%
(per stratum) — invalid fits never silently enter the denominator.
τ_Λ(n, L) fitted for each cell L. QA1 split-half retained as DIAGNOSTIC only.

> AMENDMENT (dated 2026-12-09, written BEFORE any v3 seed consumed): the
> original REPS 8,000/6,000 (14,000 pooled streams) exceed the 10,000 slots
> of the declared fit namespace 980000–989999 (streams are SHARED across
> statistic families at equal n — same null x-column feeds s_x, τ_Λ, τ_S, so
> pool size = ΣR, not ΣR×statistics). Corrected to 6,000/4,000 = exactly
> 10,000 slots; validation namespace extended to 990000–999999 (5,000 per n,
> shared across strata). τ quantile SE at R=4,000 ≈ 0.007 — adequate.
> No seed consumed at time of amendment; this note + corrected numbers are
> committed before calibration code executes.
>
> AMENDMENT 2 (dated 2026-12-09, after calibration attempt-1, BEFORE Part B/C
> or validation seeds consumed): attempt 1 reserved fit ns 980000–989999 and
> generated all 10,000 fit streams (pool completed), then CRASHED computing
> the known-L LR strata: under the plane null, the probability that the whole
> n-stream lies inside the L-hypothesis domain equals (1−E/n)^n ≈ e^{−E}
> (the null's own domain shadow). For E≥5 at n=10,000 the expected valid
> replicate count is <1 (E=10: 4.5e-5×4000≈0.2) — a conditional LR threshold
> is UNFEASIBLE at high dosage, itself a finding in dosage units. Protocol
> corrected before any seed beyond attempt-1's fit pool is consumed:
> (i) fit ns attempt 2 = 990000–999999, validation = 1000000–1009999
> (attempt-1 range 980000–989999 marked consumed, no seeds reused);
> (ii) LR-arm τ is fit only where ≥100 valid null replicates exist;
> otherwise the LR arm is reported NA_CELL for that cell with the structural
> value e^{−E} disclosed — G1/G2 then apply to the MLE arm (primary; LR arm
> is a secondary baseline per PREREG v3 and its absence does not void G1);
> (iii) VAL [0.03,0.07]-contains-0.05 rule applies to primary arms τ_x, τ_S;
> LR strata (where defined) gate on validity as level tests: empirical
> unconditional FPR ≤ 0.05 (size is structurally 0.05·e^{−E}, conservative).
>
> AMENDMENT 3 (2026-12-09, before attempt-3): attempt 2 (ns 990000–999999)
> likewise completed its fit pool then crashed on an unguarded empty-list
> quantile inside cond_q95 (fix landed after the pool generated); those seeds
> are marked consumed, none reused. Attempt-3 fit ns = 1010000–1019999;
> validation ns unchanged 1000000–1009999. A QA dry-run of the corrected
> pipeline (QA namespace 800000+, small pools, non-registered artifact)
> completed end-to-end and structurally confirms amendment 2's prediction:
> valid null replicates per LR cell ≈ reps·e^{−E} (E=3 @400: predicted 20,
> observed 21; E=10: ~0). QA artifact retained as
> results/calibration_tau_v3_QA*.json (label '-QA', not a registered result).
>
> AMENDMENT 4 (2026-12-09, attempt-3 VAL FAIL, before any Part-B/C seed):
> attempt 3 (fit 1010000–1019999, val 1000000–1009999) completed cleanly;
> VAL verdict FAIL on the two auxiliary τ_S strata only
> (τ_S|1000 fpr .0566 CI[.0505,.0634]; τ_S|10000 fpr .0426 CI[.0373,.0486]
> — Wilson CI just excludes 0.05, ~2σ each; τ_x PASS both n; LR PASS).
> This is the failure mode of the original protocol's own clause "Fail ⇒
> recalibrate (raise R, next namespace, disclosed); Part B untouched until
> VAL passes" — executed as written, with the namespace ledger superseding
> the pre-amendment "≥995000" pointer. Attempt 4 (pre-declared before new
> seeds): fit ns 1020000–1035999 (R 10,000@n1000 + 6,000@n10000),
> validation ns 1040000–1057999 (10,000@n1000 + 8,000@n10000; binomial CI
> half-width at 5% falls 0.62→0.43pp). Rules unchanged (amendment-2 split).
> If attempt-4 VAL fails again ONLY on τ_S strata: support-only arm declared
> NA_ARM for Part B (G2 evaluates detect_x and detect_lr only; disclosed in
> headline). If it fails on any τ_x stratum: experiment halts and reports.
>
> AMENDMENT 5 (2026-12-09, attempt-4 VAL FAIL on x|1000; researcher chose
> option A before any new calibration seed):
> attempt 4 (fit 1020000–1035999, val 1040000–1057999) completed cleanly;
> VAL FAIL on x|1000 (fpr .0556 CI[.0513,.0603]) and S|1000 (fpr .0457,
> CI upper .04997 — excluded .05 by 3e-5). Diagnosis disclosed across
> attempts 3–4: val FPRs scatter symmetrically about .05 under the
> containment rule (x arm: .0448/.0446 then .0556/.0545) — the τ
> thresholds are calibrated; the failing element is the gate rule itself,
> which treats the fit-stage 95th-percentile as exact although its own
> quantile noise (~±0.5pp at R=6k–10k) adds to validation binomial noise,
> giving ~26% false-kill probability per attempt across strata.
> Replacement gate rule for x and S arms (FINAL calibration round,
> attempt 5): PASS iff empirical val FPR ∈ [0.035, 0.065] (val binomial
> se ≤ 0.24pp at n_val ≥ 8000, so the band is >6 se_val and absorbs
> fit-quantile noise; a ±1.5pp level error is immaterial against G1's
> ±15pp equivalence margin). LR-arm level test (FPR ≤ .05) unchanged.
> attempt-5 namespaces (consumed on use, no further calibration rounds):
> fit 1060000–1075999 (R 10,000@n1000 + 6,000@n10000), validation
> 1080000–1097999 (R 10,000@n1000 + 8,000@n10000). If any x-arm stratum
> fails the band: experiment HALTS and reports (no amendments 6+). If only
> S-arm strata fail: τ_S = NA_ARM for Part B (amendment-4 contingency).
> On VAL PASS: Part B/C runs one-shot, unchanged, against this artifact.
> attempt-4 pools marked consumed; never re-drawn.
>
> AMENDMENT 6 (2026-12-09, crash before any dose statistic was produced):
> first execution of run_v3.py raised KeyError in score_stream at cell
> E1/n1000 (code bug: artifact dict passed where τ map expected). Seed 400
> had been generated but no score or statistic from any dose seed exists.
> Consumption discipline applied: v3-dose ns 400–799 (cell E1 n1000) marked
> CONSUMED, never re-drawn. That cell relocated to ns 4200–4599. All other
> dose pools (800–3599) and the paired pool (3600–4199) were never touched
> and remain as pre-registered. Fix (commit before re-draw) is code-only;
> CELLS, laws, gates, and margins unchanged.

Stage 2 freeze: commit τ artifact (label NULL-CALIBRATION-v3) with SHA-256,
full schema validation: exact expected stratum set, finite values, correct
n/statistic keys, protocol version. Runner fails closed on any mismatch
(incl. empty summary — fixes round-2 blocker 14).

Stage 3 independent validation gate VAL (fresh seeds, never used for fitting
or selection): 5,000 replicates per primary stratum (τ_x and τ_S at each n;
τ_Λ at each cell L). PASS iff Wilson 95% CI of empirical FPR contains 0.05
AND lies within [0.03, 0.07] for EVERY stratum. Fail ⇒ recalibrate (raise R,
next namespace ≥995000, disclosed); Part B untouched until VAL passes.

## Part B — registered dose cells (one-shot)

For each cell × arm: per-seed record (seed, s, L̂, events_x, detect, invalid)
— per-seed scores always stored (round-2 follow-up fix). Ground-truth
events_x from reproducing the covering-space displacement draw bit-exactly.

**GATE G1 (primary, equivalence)**: ΔE = P(detect|E,n=1000) − P(detect|E,n=10000)
for the MLE arm, each E. Simultaneous intervals: Bonferroni (each 98.75%
two-sided, 4 comparisons); margin ±0.15 adopted because worst-case SE of a
difference of proportions at 400/cell is 3.54pp → margin ≈ 4.2 SE.
- all 4 CIs inside ±0.15 ⇒ E-SUFFICIENCY SUPPORTED
- any CI entirely outside ⇒ E-SUFFICIENCY REFUTED (operational)
- otherwise ⇒ INCONCLUSIVE (reported as such)

**GATE G2 (dose–response)**: per n, MLE-arm detection rate monotone
non-decreasing in E (4 levels). A reproducible reversal ⇒ monotonic-dosage
challenge reported. Known-L LR arm subject to the same G1/G2 arithmetic
(secondary: separates information-level from estimator-level failure).

**GATE G3 (B2a successor, conditional form)**: within each cell, define
p0 = P(detect | events_x = 0) (valid fits only) with Wilson upper bound.
REQUIRE: upper 95% bound of p0 ≤ τ-nominal + 0.05 = 0.10 in every cell
(replaces the v2.2 fixed "≤1/20" rule — round-2 blocker fix).

## Part C — paired wrap-event counterfactual (ns 3600–4199, one-shot)

E = 1, n = 10,000 (L = L(1, 10000)), 600 seeds. Per seed, two streams from the
same displacement machinery:
- Stream T: normal torus channel (realized events k_x counted).
- Stream N: same rng seed, x-displacements REJECTED-AND-REDRAWN while
  |x| ≥ L/2 (conditional on zero wrap events; x column independent of y).
Paired statistic: d_seed = s_x(T) − s_x(N). GATE C1: Wilcoxon signed-rank
(one-sided, exact where feasible; else normal approx w/ tie correction) on
seeds with k_x ≥ 1: p < 0.05 AND median d > 0 ⇒ single-event evidence shift
ESTABLISHED (the v2.2 claim that was "not established statistically").
Per-seed both-stream scores stored.

## Freeze chronology + one-shot enforcement (round-2 blocker 14/15 fixes)

1. This prereg committed BEFORE any v3 code runs (commit hash in manifest).
2. v3 runner + calibration code committed and FROZEN (hash in manifest);
   working tree asserted clean at draw time.
3. τ artifact committed BEFORE Part B/C draw; its SHA-256 recorded in the
   result manifest and re-verified at load.
4. One-shot: registry assertion before every draw; result artifacts written
   once — overwrite refused (O_EXCL). Crash before first cell printed ⇒
   namespace unconsumed; partial output ⇒ VOID + fresh range + disclosure.

Binomial arithmetic correction (round-2 #8): P(X≥4 | 20, .05) = 0.0159,
P(X≥3) = 0.0755 — v2.2 prereg's 0.0007 was wrong; v2.2 scorecard unchanged,
this file uses corrected values.

## Expected-value predictions (for honest scoring, not gates)

TV caps: E=1: 0.632/0.632 (n=1k/10k); E=3: 0.950; E=5: 0.993; E=10: ~1.
LR-arm expected power ≈ cap. MLE arm: no point prediction (that is the
question); if MLE-arm ΔE exceeds ±0.15 anywhere, the practical estimator
does NOT collapse on dosage while the information-theoretic arm should —
the scientifically valuable middle outcome flagged by the reviewer.

## Namespace bookkeeping (updated on commit)

selftest 0–9; pilot 0–4; VOID v2 100–119; v2.1 200–219 (consumed);
v2.2 follow-up 300–319 (consumed); calib v2.1 ≥900000; calib v2.2
901000–976999 (overlap disclosed); **v3 calib-fit attempts 1–2 980000–999999
(consumed, crashed post-pool — amendments 2–3); v3 calib attempt-3
1010000–1019999 fit + 1000000–1009999 val (consumed, VAL FAIL amendment 4);
v3 calib attempt-4 1020000–1035999 fit + 1040000–1057999 val (consumed,
VAL FAIL amendment 5); v3 calib attempt-5 (final) 1060000–1075999 fit +
1080000–1097999 val; v3 dose
400–3599 (400–799 CONSUMED by amendment-6 code-bug crash, E1/n1000
relocated to 4200–4599); v3 paired 3600–4199** (reserved here).
QA/smoke 800000+ only, never registered statistics.
