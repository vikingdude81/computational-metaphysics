# PREREG v6 — OVERVIEW (staged batteries, 2026-12-12)

Phase title (adopted from adversarial review, docs/reviews/
chatgpt-review-v5-v6design-2026-12-12.md):
**Hidden Identification v6 — Observational Equivalence, Geometric
Invariants, and the Limits of Structural Inference.**

v6 separates four mechanisms that v5 conflated:
1. sampling / support effects,
2. local geometric structure,
3. global topology,
4. observer-dependent identifiability.

## Binding policy (from the review, adopted)

> Do not consume the next CONFIRMATORY namespaces until the
> observational-equivalence controls have been repaired and independently
> validated.

Consequently NO confirmatory seed ranges are assigned in this file. Each
staged battery below is registered separately, one file each, and only
after the preceding gate-relevant battery is adjudicated.

## Stages

- **v6.0 — reproducibility (RUNNING, no gates).**
  (a) Bit-exact X99 + 4070Ti replication of the v5 dose
  (fleet ids cm-v5-replicate-{x99,4070ti}). NOTE (review §6): bit-exact
  replication establishes computational reproducibility only — it reuses
  the original draws and cannot independently confirm statistical
  findings.
  (b) WM sampler density-match audit — DONE,
  results/density_match_audit_v6.json: H²₁ = 3.36e-8 at E3|n10000 @4001
  grid; cloud-level TV upper bound ≈2.6pp (corrected 2026-12-12:
  √(1−(1−H²₁)^{2n}); the earlier 1.83pp figure was the joint Hellinger
  distance, not a TV bound); O(step²) convergence on the
  4001/16001/64001 ladder; 250k-draw two-sample KS never rejects at
  α=0.01 (coefficient corrected to 1.628).
- **v6.1 — G6A null-control adjudication battery.** Registered in
  docs/PREREG_v6_1.md. Diagnostic-namespace draws only.
- **v6.2 — G6B geometry/topology battery (DRAFT, unregistered).**
  Environments: flat torus, flat Klein bottle, wrapped cylinder (all
  locally Euclidean — built-in falsifier: a local curvature detector must
  NOT separate them), sphere (positive-curvature positive control),
  hyperbolic surface (negative-curvature positive control).
  Observer-interface ladder I0 (1-D marginals) → I1 (2-D local
  coordinates) → I2 (metric balls below injectivity radius) → I3
  (multi-scale neighborhood graph) → I4 (trajectories + frame transport)
  → I5 (full quotient, oracle only). No manifold id, hidden period, seam
  coordinates or generator metadata ever exposed.
  Observers: O9 local PCA/covariance; O10 geodesic-ball volume scaling
  A(r)=πr²(1−K r²/12+O(r⁴)); O11 persistent homology over BOTH F₂ and
  F₃ (torus (1,2,1)/(1,2,1) vs Klein (1,2,1)/(1,1,0) — mod-2 alone is
  blind to torus-vs-Klein); O12 frame-transport/holonomy; O13
  density-only negative-control classifier.
  Gates G6B.1–G6B.6 as in review §3 (thresholds design-only until
  prospective power calc freezes them).
  Reviewer design notes (2026-12-12 ChatGPT thread, archived; adopt at
  registration only after independent verification): learner ladder
  starts at gradient-boosted trees, not deep nets; keep training,
  hyperparameter selection, threshold fitting, calibration validation
  and final test in SEPARATE namespaces; q95-style calibration
  thresholds carry finite-pool uncertainty — prefer an order-statistic
  threshold rule with an explicit finite-sample guarantee + tie
  handling + independent conditional validation; paired-difference CIs
  must use a pre-specified validated paired method (boundary-aware
  score interval) when rates approach 0/1, not the (b+c)/N² plug-in
  variance; bit-exact machine replication ≠ statistical confirmation
  (fresh namespaces buy the latter).
- **v6.3 — G6C O8+ challenger (DRAFT, unregistered).** O8 frozen exactly
  as in v5; challenger O8+ = gradient-boosted trees on richer L-blind
  statistics (extreme order stats + top spacings, empirical quantile
  profiles, standardized kurtosis/moments, characteristic-function
  magnitudes at fixed frequencies, multi-resolution histogram/boundary
  density, support×likelihood interactions). One model + threshold per
  n-stratum: τ = Q₀.₉₅(s|H₀,n); never E- or L-aware at inference.
  Registered non-inferiority margin vs O5 stays −5pp (NOT relaxed);
  comparison vs O1 also required. Training / hyperparam / threshold-fit /
  calibration-validation / test in disjoint namespaces.
- **v6.4 — G6D E1 union-rule battery (DRAFT, unregistered).**
  Latent wrap probability P(W≥1)=1−(1−1/n)ⁿ → 1−e⁻¹=63.21%; exact joint
  TV(Pₙ,Qₙ)=1−(1−p)ⁿ gives decision-theoretic power ≤ min(1,α+TV)≈68.2%
  at α=0.05, attainability NOT assumed: include a known-L
  Neyman–Pearson likelihood-ratio oracle as the achievable ceiling.
  Jointly calibrated union observer:
  S_U(X)=max{F_{0,1}(−u(X)), F_{0,5}(s₅(X))}, τ_U=Q₀.₉₅(S_U|H₀),
  D_U=1[S_U≥τ_U]. (Uncalibrated OR of two 5% rules inflates to ~8.75%
  at 1.25% overlap.) Primary cells E1 at both n; paired CIs vs each
  constituent; minimum meaningful improvement 5pp.
- **v6.5 — independent confirmation.** Fresh confirmatory namespaces
  (assigned only after registry audit incl. QA + failed attempts) and a
  second implementation of generators/scoring.

## Pre-dose release checklist (binding for every confirmatory battery)

1. v5 G5B comparator reconciled in all summaries: **O1 vs O2** (was
   mislabeled vs O5 in chat briefs only; repo always correct).
2. X99/4070Ti replication archived (v6.0a).
3. One shared score-and-decision function across calibration,
   validation and dose.
4. Unit tests: lower-tail, upper-tail, threshold ties, invalid-fit.
5. Model/threshold/source/env-generator hashes pinned in manifest.
6. WM approximation error quantified at full-cloud level (done v6.0b).
7. O7′ validated on fresh nulls even though frozen.
8. Observational equivalence proven or explicitly bounded for every
   negative control.
9. Prospective power calculation; multiplicity correction locked.
10. Detectors, geometry parameters, acceptance margins frozen.
11. RNG substream + namespace collision audit against the FULL registry.
12. Halt rules and claim ceilings defined before dose execution.

## Statistical implementation fixes for all v6 batteries

- Paired CIs: replace the (b+c)/N² plug-in with a pre-specified
  boundary-aware paired score interval (Farrington–Manning/Newcombe
  family), appropriate near rates 0/1.
- Equivalence testing: equivalence is asserted only when the
  multiplicity-adjusted CI lies entirely inside a registered margin
  (never "p>0.05 ⇒ equivalent").
- Calibration thresholds: order-statistic rule with explicit
  finite-sample guarantee and tie handling, plus independent
  conditional validation.
- G5D note (no retroactive change): v5 evaluated 8 arm-cells with a
  4-test one-sided Bonferroni; the intended inferential guarantee must
  be stated explicitly in v6 IUT designs.
