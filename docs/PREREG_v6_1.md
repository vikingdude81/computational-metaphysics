# PREREG v6.1 — G6A null-control adjudication battery (registered 2026-12-12)

Status: REGISTERED, not yet executed (engine implementation pending).
Diagnostic battery: consumes DIAG-series namespaces only. No confirmatory
namespace is consumed by v6.1, and v6.2+ confirmatory ranges remain
unassigned per docs/PREREG_v6_OVERVIEW.md policy.

Immutable after reservation except by dated amendment. Any partial run
VOIDS its namespace (fresh range + disclosure).

## Question

Is the v5 G5C violation (O5 Δ=−0.075, O7′ Δ=−0.055 at E3|n10000, torus
vs wrapped_matched) explained by (a) numerical approximation of the WM
sampler, (b) calibration tail mismatch, (c) statistical fluctuation
under exact equivalence, or (d) information leakage beyond the
registered interface? No mechanism claim is licensed before this
battery adjudicates.

## Prior diagnostic (v6.0b, already run, no gates)

results/density_match_audit_v6.json: H²₁=3.36e-8 (E3|n10000, 4001-grid),
cloud-level systematic-offset bound ≈1.83pp, O(step²) ladder
convergence, KS non-rejection at 250k draws.

## Arms and controls

Primary cells: E3|n10000, E5|n1000 (the two G5C hot cells).
Observers: O5, O7′ (the two violating arms) + O1 (indifferent in v5;
positive control that the pipeline is alive).
REPS = 4000 clouds per (arm, cell) (review §2 planning target).

Arms (all B-class x-column streams, SIGMA=2.0, L_of as v5):
- A1 torus (reference)
- A2 torus, independent second draw (C2 same-law control)
- A3 WM grid 4001 (as v5)
- A4 WM grid 64001 (C4 ladder rung)
- A5 WM-HIPREC: independent high-precision sampler — periodized
  Gaussian CDF by adaptive quadrature (absolute error ≤1e-12),
  inverse sampled by Brent root-find per uniform draw (bracket
  tolerance ≤1e-12). Whole-cloud law error bounded by
  n·TV(dose-arm, true periodized) with TV from the quadrature
  certificate.

Controls without dose draws:
- C1 exact identity: feed A1's arrays under the WM label; scores and
  decisions must be BIT-identical to A1 (and to A3 when arrays equal).
  Any difference ⇒ implementation broken or out-of-interface info.
- C3 label permutation: permute environment labels over pooled
  (A1∪A3) clouds; permutation test of detector-label association,
  B=10,000 permutations, diagnostic p reported (no gate).
- C6 tail audit: per (arm,cell): support endpoints, max|x|, top-10
  order statistics, tail counts at 0.49L/0.45L; differences must be
  consistent with the registered numerical bounds + binomial noise
  (2-sided 99% bands).
- C7 calibration replay: rerun the v5 tau calibration decision path
  through the SHARED score-and-decision function used by dose;
  threshold semantics must be identical (bitwise on scores).

## Gates (all pre-registered; Bonferroni over the 8 listed comparisons,
z = 2.638 for family-wise 0.01 two-sided)

Equivalence is asserted ONLY when the adjusted CI lies entirely inside
the registered margin ±0.03 (3pp) — never from p>0.05.

- G6A.1 (identity): C1 bit-identity. PASS iff exact.
- G6A.2 (same-law): O5, O7′ Δp(A1−A2) per hot cell (4 comparisons)
  with boundary-aware paired-score CIs ⊂ ±0.03.
- G6A.3 (grid refinement): Δp(A1−A3) vs Δp(A1−A4): |Δ(A4)| < |Δ(A3)|
  at both cells for BOTH observers (descriptive ladder direction) AND
  Δp(A1−A4) CIs ⊂ ±0.03 (2 of the 8 adjusted comparisons).
- G6A.4 (hiprec decisive): Δp(A1−A5) CIs ⊂ ±0.03 for O5 and O7′ at
  both cells (4 of the 8 adjusted comparisons).
- G6A.5 (tails): C6 consistency at every (arm,cell).
- G6A.6 (calibration replay): C7 bitwise identity.
- G6A.7 (multiplicity sanity): report P(≥1 nominal violation in 40
  v5-G5C comparisons | exact nulls) ≈ 1−0.95⁴⁰ = 87.1% under the
  independence illustration as a limits-of-inference paragraph; no
  retroactive change to any v5 verdict.

Adjudication map (registered):
- G6A.2 PASS + G6A.4 PASS ⇒ numerical-artifact + fluctuation reading
  SUPPORTED for the G5C violation; the form-sensing reading gets NO
  support from v5.
- G6A.4 FAIL (torus vs HIPREC still separated beyond margin) ⇒
  leakage/out-of-interface mechanism NOT excluded; before any
  mechanism claim, v6.2's strict-I0 equivalence construction is the
  next registered step.
- Any FAIL of G6A.1/G6A.6 ⇒ engine defect: halt, fix, re-run v6.1 in
  fresh namespaces; no v6.2 until clean.

## Seed namespaces (reserved before drawing; crashed attempts stay consumed)

Registry series "v6.1-diag": 3010000–3099999.
Per arm-cell block of 4000, order A1,A2,A3,A4,A5 × (E3|n10000,
E5|n1000): 8 blocks × 4000 = 32,000 seeds → 3010000–3041999.
Permutation control uses deterministic relabeling of dose draws
(no new seeds). Collision audit vs full registry run at launch
(CHECKLIST item 11).

## Halt rules

- Any gate infrastructure error (import, hash, registry) ⇒ halt before
  first draw; namespace unreserved until first cloud drawn.
- G6A.1 or G6A.6 failure mid-run ⇒ full disclosure, namespace consumed.
- No new observer, margin, cell or statistic may be added post-draw.
