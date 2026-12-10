# PREREG v4 — Observer Architecture and Hidden-Form Accessibility

Status: PRE-REGISTERED 2026-12-10, before any v4 seed is consumed.
Prereg commit: (this commit; recorded in artifact as prereg_commit).
Author: repo agent, on user directive "yes lets proceed with all of it",
adopting the external review's observer-battery proposal
(docs/reviews/external_review_chatgpt_2026-12-10.md) folded with the
v3 RESULTS pointer to (E,n)-local null thresholds.

## Motivation (what v3 left open)
1. v3 G1 REFUTED E-sufficiency *for the registered 40-point-grid detector*.
   The external review's grid-resonance grouping (E5/n1000: 79/79 vs 74/321
   detections by smallest admissible candidate; E3/n10000: 236/239 vs 0/161)
   shows grid quantization is a live competing explanation. Generality of the
   n-dependence claim is unresolved.
2. v3 G3 FAILED because a single global per-n τ_x does not bound zero-event
   false alarms; ERRATUM 2026-12-10 also voided the S-arm (tail mismatch).
3. Open question (reviewer's framing, adopted): with observations O held
   identical, how much does inference architecture I_theta determine whether
   form F becomes accessible (F_hat = I_theta(O))?

## Calibration nulls (AMENDED pre-run, no seeds consumed — see note)
NOTE DESIGN-AMENDMENT 0 (2026-12-10, before any v4 seed): the first draft
calibrated per-cell against LOCAL torus zero-event streams. Withdrawn
pre-run for two reasons:
 (i) Product-measure degeneracy: periodized-Gaussian vs truncated-Gaussian
     differ per sample only by fold mass ~E/n (n·H² ~ 1e-3 at our n) —
     NO test can exceed alpha+0.1% power at any cell. The experiment would
     be dead on arrival for every arm.
 (ii) A torus zero-event stream is not a null for *identification*:
      P_plane(zero events) = (1-E/n)^n ≈ e^{−E}. Conditioning the null on
      zero events confuses conditional with unconditional NP — the exact
      error the external review flagged for the LR arms (finding #3), and
      the error that made v3's G3 ceiling invalid as a gate.
FINAL design: per (cell,arm) thresholds τ calibrated against the UNCONDITIONAL
NO-IDENTIFICATION null — plane i.i.d. N(0,sigma) streams at the cell's n
(v3 convention; plane nulls are E-independent, but E-dependent arm stats
(O6 lam, O7 features) are evaluated per cell on the same pool). Nominal
FPR 5% per cell-arm, computed unconditionally (invalid fit => -inf counted
as non-detection, v3 convention). v3-style zero-event ceilings are NOT gates;
zero-event rates are reported as diagnostics only.

Cells and dosage (unchanged from v3): CELLS = E{1,3,5,10} × n{1000,10000};
L_cell = 2σ·Φ⁻¹(1−E/(2n)) exact inversion (v3_common.L_of); σ=2.0; L2=5.0;
observer class B x-column.

## Observers (all score the SAME stream x; arm decision uses τ(cell,arm))
- O1 CORRECTED-SUPPORT: u = 2·max|x|; detect iff u <= τ; τ = 5th percentile
  of u on the plane null at that n (fixes the ERRATUM-verified v3 tail
  mismatch: v3 calibrated the upper tail but detected the lower).
- O2 REGISTERED-GRID: axis_stat on GRID40 = exp-linspace(1,32,40), identical
  code path to v3 (observers.axis_stat); detect iff s >= τ; τ = 95th pct of s
  on the plane null at that n (unconditional: invalid fit counted as -inf
  => non-detect); invalid rate recorded per arm.
- O3 FINE-GRID: same statistic, GRID400 = exp-linspace(1,32,400).
- O4 SHIFTED-GRID: same statistic, GRID40 shifted multiplicatively:
  candidates = exp(linspace(0,ln32,40) + δ), δ = default_rng(seed)
  .uniform(0, ln(32)/39) — deterministic per seed, drawn BEFORE the stream.
- O5 CONTINUOUS-MLE: s = (max_L ll(x;L) − ll_unwrapped)/n with L continuous
  on [1, 64]: coarse exp-linspace(1,64,400) argmax + linspace
  (L[i−1], L[i+1], 200) refinement (estimate_1d pattern, wider span).
  detect iff s >= τ.
- O6 KNOWN-L ORACLE: lam = (ll(x; L_cell) − ll_unwrapped)/n (domain
  violation => non-detect); τ = 95th pct on plane null at that n,
  unconditional counting. This is the information-theoretic reference arm
  (v3 amendment-2 correction: an unconditional known-L NP test is feasible
  at high E).
- O7 LEARNED (exploratory tier): logistic regression (numpy IRLS, L2=1e-3,
  ≤50 iters) on features z = [max|x|, mean x², s_GRID40 (0 if invalid),
  invalid_flag, frac|x|>=1, frac|x|>=2, frac|x|>=L_cell/4], standardized on
  null-pool moments. Trained per cell on null-pool streams (label 0) vs
  TRAIN-EVENTFUL pool (label 1, ns below, drawn from the same channel law as
  dose cells). τ = 95th pct of predicted p on null-pool streams. detect iff
  p >= τ. No dose seeds touch training.

Arms O1..O6 are confirmatory; O7 exploratory (its gates are reported, never
headlined).

## Pools and namespaces (registered before drawing; never reused)
- CALIB-FIT NULL (plane): n1000 ns 1100000–1105999 (6000);
  n10000 ns 1106000–1111999 (6000).
- CALIB-VAL NULL (independent plane): n1000 ns 1112000–1115999 (4000);
  n10000 ns 1116000–1119999 (4000).
- TRAIN-EVENTFUL (O7 only, torus law): 1000 seeds per cell,
  ns 1180000–1187999.
- DOSE: 400 seeds per cell, ns 5000–8199 (contiguous 400-blocks in CELLS
  order).
- QA/smoke runs: ns 850000+ only, NEVER registered (QA flag in code).

## Calibration protocol and VAL gate (amendments-4/5 lessons built in)
Fit-quantile noise and val binomial noise both scatter realized FPR about
5%; v3's containment gate false-killed ~26%/attempt. Therefore:
- VAL PASS for stratum (cell,arm) iff FPR_val ∈ [0.035, 0.065] (fixed band;
  sized for m_val=4000: val 1σ ≈ 0.34pp, fit-quantile 1σ ≈ 0.7pp combined
  ≈ 0.5–0.8pp => band ≈ ±2σ or tighter).
- HALT RULE: any stratum out of band => halt; protocol amendment must be
  committed BEFORE any new seed is drawn; consumed pools stay consumed
  (v3 discipline verbatim).
- CONSERVATIVE-FPR NOTE: with unconditional counting, τ may land at -inf
  (e.g. O6 at high E where nearly all plane nulls are domain-invalid). Then
  realized FPR = null valid-rate, which can be << 5%. VAL PASS escape for a
  stratum with tau == -inf: FPR_val <= 1.5 x (1 - E/n)^n (the analytic
  plane valid-rate ceiling; for O6 validity == no wrap event under the
  cell's own dosage). Artifact records tau = -inf. Power comparisons in
  G4-B..G4-G use each arm's realized FPR.
- τ artifact: results/calibration_tau_v4_attempt{K}.json (+_validated),
  O_EXCL, full schema: label, sigma, grid names, per-stratum
  {key, E, n, arm, reps, invalid, tau, rule}, sha256 recorded downstream.
  Schema validation in run_v4 REQUIRES the exact full stratum key set
  (no empty-list acceptance — ERRATUM fix #6b).

## Gates (scored on the one-shot dose draw)
- G4-A CALIBRATION SANITY: run-gate: all VAL strata pass bands (above).
- G4-B ARCHITECTURE EFFECT (central; confirmatory): hot cells {E5|n1000,
  E3|n10000} — pre-registered here, selected from the external review's
  artifact grouping (post-hoc selection disclosed; comparisons capped at 2).
  Δ = det_rate(O2) − det_rate(O5) per hot cell; Wald 98.75% CI (Z_BONF
  = 2.4977). ESTABLISHED if any CI excludes 0; else NOT ESTABLISHED.
- G4-C RESONCE-ABATEMENT (confirmatory): four comparisons at hot cells
  {O3 vs O5, O4 vs O5} each: equivalence ±15pp (CI strictly inside ±15pp).
  SUPPORTED if ≥3 of 4 inside; REFUTED if any CI fully outside; else
  INCONCLUSIVE.
- G4-D E-SUFFICIENCY UNDER O5 (the generality test — headline): v3-G1
  equivalence structure verbatim on O5 detect rates: per E, Δ = p(n1000)
  − p(n10000), ±15pp margin, 98.75% CI. Any "outside" => E-sufficiency
  refuted beyond grid quantization; all inside => E-sufficiency restored
  for the continuous observer.
- G4-E MONOTONICITY: O5 detect rate non-decreasing in E within each n
  (sample rates, v3 G2 convention). Reported for O2 as contrast.
- G4-F ORACLE CEILING: per cell, CI(O6 rate − (1−e^{−E})) inside ±15pp =>
  ceiling operationally realized by known-L observer; count reported.
- G4-G LEARNED PARITY (exploratory): per cell rate(O7) ≥ rate(O5) − 15pp
  (point estimate); count only.

## One-shot discipline (v3 rules verbatim)
Registry reservation before drawing (fail-closed on overlap); O_EXCL
artifacts; working tree asserted clean at draw time (clean_tree); τ sha
recorded in result manifest; crashed attempts consume their namespaces and
are disclosed as amendments before any re-draw.

## Replication
X99 runs engine/replicate_v4.py on the SAME registered namespaces and the
SAME validated τ artifact: re-execute all observer score paths, field-diff
against the one-shot artifact. Terminology per ERRATUM: booleans/ints exact;
floats atol 1e-12 => "numerically reproducible within tolerance" (also
recompute all gates). Individual paired comparisons included where the
artifact stores per-row fields.

## Expected outcomes (stated before drawing, falsifiable)
- If grid resonance explains v3: G4-B ESTABLISHED at hot cells; G4-C
  SUPPORTED; G4-D likely INCONCLUSIVE/inside at E5 (E-sufficiency
  partially restored for O5).
- If n-dependence is real beyond architecture: G4-D shows "outside" at
  E5 or E3 for O5 — then v3's headline generalizes and the
  L(E,n) gauge reading stands.
- G4-F should be SUPPORTED for E≥3 per the (1−E/n)^n argument; failure
  would indicate a bug, not a discovery.
