# PREREG_v5 — Detection → Discovery: blind observers and mechanism controls

Pre-registered 2026-12-11, BEFORE any v5 seed is consumed. Governs
`engine/run_v5_calib.py`, `engine/run_v5.py`, `engine/replicate_v5.py`.
Nothing in this file may be edited after a v5 namespace is reserved except by
dated DESIGN-AMENDMENT blocks written before new seeds (v3/v4 discipline).

## Question

v4/v4.1 established F̂ = I_θ(O): instrument choice moves detection ~65pp on
identical streams. What v5 asks:
1. **Generalization:** does a BLIND pooled learner (no cell-L-dependent
   features, trained on other cells only) match the hand-built refined MLE on
   unseen dose cells? (The v4.1 learner saw an L-dependent feature and was
   trained per cell; this is the clean test of learned inference.)
2. **Mechanism vs signature (confirmatory):** do lattice-model observers fire
   at the same rate on NON-wrapping environments whose density merely has a
   support cliff? (v4 showed this qualitatively; v5 registers it.)
3. **Epistemic ceiling:** can ANY registered observer separate the true torus
   channel from `wrapped_matched` — a sampler producing the *identical density
   with no wrapping mechanism*? Registered expectation: no (TV≈0 by
   construction); an observer that does is broken, not clever.

## Environments (univariate x-axis; L2=5.0 fixed y-channel as v3/v4)

Cells: E ∈ {1,3,5,10} × n ∈ {1000,10000}; Lc = L_of(E,n) exact (2σ=4,
L = 2σ·Φ⁻¹(1−E/2n)). SIGMA=2.0. Streams via `env.observer_stream(kind, Lc,
L2, SIGMA, n, "B", seed)[:, 0]` — all five arms below:

- `plane` (ENV-NULL): no identification.
- `torus` (ENV-TOR): wrap at Lc. Target mechanism.
- `trunc_gauss` (ENV-TRG): N(0,σ) truncated to [−Lc/2, Lc/2) — cliff, no wrap.
- `bounded_uniform` (ENV-UNI): U[−Lc/2, Lc/2) — artificial boundary, no wrap.
- `wrapped_matched` (ENV-WM): inverse-CDF draws from the numerically
  periodized-Gaussian density (v2 obj-8 sampler `wrapped_matched_1d`,
  4001-pt CDF grid). NO wrap/fold anywhere in the generator. Density-identical
  to the torus x-channel by construction.

## Observer battery (confirmatory tier)

All decisions per-row on the SAME stream (paired analysis is the registered
statistic; see Statistics).

- **O1** support detector: u = 2·max|x|; decide DETECT iff u ≤ τ_O1,E,n
  (plane-calibrated q95). PROMOTED from exploratory v4 role.
- **O2** lattice statistic on registered GRID40 (exp-linspace(1,32,40)),
  τ plane-calibrated q95.
- **O5** refined-grid continuous MLE (renamed per review; grid exp(1..64,
  400) + 200-pt refine), τ plane-calibrated q95.
- **O7′** v4.1 per-cell support-feature logistic + τ_p, FROZEN models/taus
  REUSED verbatim from `calibration_tau_v41_attempt2_validated.json`
  (sha 1e05e7e8…). Contamination argument: those models saw only v4.1
  namespaces (1224000–1251999); v5 dose streams are disjoint seeds.
- **O8 BLIND POOLED LEARNER (new, star):** ONE logistic per n (2 models
  total), trained ONCE on pooled plane vs pooled torus streams from the
  TRAIN CELLS ONLY: (E1,E10) × {1000,10000}. Features = the v4.1 O7′ feature
  set MINUS the cell-L feature:
  [max|x|, mean x², frac|x|≥1, frac|x|≥2, s2_raw(GRID40 stat),
  s2_none flag]. No feature depends on the cell's Lc; s2_raw is an L-blind
  grid-max statistic. Standardization per pooled class as in v4.1 IRLS
  (l2=1e-3, ≤50 iters). Decision rule FIXED: p ≥ 0.5 (no per-cell τ).
  TEST cells include (E3,E5) — never seen in training (generalization arm).
  O8 feature extraction MUST assert np.array_equal against the full-path
  `o7_features(...)[0..5]` on the first stream of each cell (fast-path
  bit-identity, v4.1 Amendment-1 machinery).

O7′, O8 use only support/grid statistics computable without knowing Lc
(O7′ additionally uses its cell's fL — that leak is registered and is exactly
what O8 removes).

- **O8m (EXPLORATORY only):** logistic torus-vs-WM contrast learner, trained
  on {E3,E5}×{1000,10000} (200/class/cell) inside FIT5 sub-namespace; tested
  on dose torus/WM rows. Expect near-chance; no confirmatory claim ever cites
  it.

## Calibration (run_v5_calib.py)

τ for O1, O2, O5 per (arm,cell) = q95 of statistic on FIT5 plane pools
(shared per-n pool, statistic evaluated per cell Lc). VAL5 gate: fresh plane
streams, 2000 per cell per arm; FPR must lie in [3.5%, 6.5%] for all 8 cells
× {O1,O2,O5}; O8 VAL: FPR on the same 8 cell pools, same band (2 models).
Any VAL FAIL → halt, report, no dose. O7′ is not re-gated (frozen; its 8/8
VAL PASS registered in v4.1).

VAL sanity probe (not band-gated): O8 hit-rate on 200 fresh torus streams per
test cell (E3,E5) must be > 0.5 at E5 cells or the run halts as
O8-UNLEARNABLE (reported, not amended away).

## Seed namespaces (reserved before drawing; crashed attempts stay consumed)

- FIT5: 1252000–1267999 (plane FIT: 8000 per n)
- TRAIN5 (O8 pools): 1268000–1271199 (2 train cells × 800 per class per n)
- TRAIN5m (O8m pools, exploratory): 1271200–1272799
- VAL5: 1272800–1288799 (plane VAL 2000×8) + 1288800–1290399 (torus VAL
  probe 200×8)
- DOSE5 (one-shot, O_EXCL): 11400–27399 (5 arms × 8 cells × 400 reps)
- QA only: ns 910000+ (never registered, never cited as results)

Registry entries named `calib-v5-*`, `dose-v5`; consumed immediately on
success; consumed-with-disclosure on crash (Amendment block required).

## Statistics (registered; paired everywhere)

Per gate: exact McNemar (two-sided, binomial on discordants) + paired Δp CI
(Wald on (b−c)/N, SE=√(b+c)/N) computed from per-row decisions on identical
streams. Marginal rates keep Wilson CIs (z=1.96) for descriptive display only.
Bonferroni within gate families as listed. All paired Δp CIs in G5A/G5B use
z=2.4977 (the α_B=0.0125 two-sided value, applied family-wide as the
conservative common choice); marginal Wilson CIs use z=1.96 descriptively.

### Gates

- **G5A blind generalization** (hot cells E5|n1000, E3|n10000; unseen at O8
  training): family of 4 tests (O8−O2, O8−O5 per cell), α_B = 0.0125.
  ESTABLISHED iff both O8−O2 CIs exclude 0 positively AND both O5−O8 CIs
  exclude no more than −5pp (registered non-inferiority margin: O8 may not be
  more than 5pp worse than O5; CI lower bound of O8−O5 > −0.05).
- **G5B O1 promotion:** O1−O2 paired at both hot cells (α_B = 0.025):
  ESTABLISHED iff both CIs exclude 0 positively and VAL PASS.
- **G5C indistinguishability (torus vs WM):** for every confirmatory observer
  and every cell: Δp = rate(torus) − rate(WM) with 2-sample Wald CI (z=1.96;
  the two arms draw disjoint seed ranges, so row-pairing across environments
  is impossible — registered here to keep the statistic unambiguous). PASS
  iff NO (observer,cell) shows |Δp| ≥ 0.05 AND CI excluding 0 (both
  conditions; a CI excluding 0 by <5pp is noise-tolerance, registered). Any
  |Δp| ≥ 0.05 with CI excluding 0 → STOP the study claims and file erratum:
  WM control is not density-matched as constructed (QA failure of our
  control, not a discovery).
- **G5D signature ≠ mechanism (trap rates):** for O2, O5, O7′, O8 on
  ENV-TRG (trunc_gauss): DETECT rate at cells (E3|n1000, E3|n10000):
  ESTABLISHED iff all four one-sided Wilson lower bounds (z=2.2414 =
  α_B 0.0125 one-sided) > 0.50 on ENV-TRG at both E3 cells. (Interpretation:
  lattice/statistical machinery systematically fires on a pure support cliff
  with no wrapping mechanism.) ENV-UNI rates reported descriptively.
- **G5E (EXPLORATORY):** O5 MLE L̂ recovery on WM vs torus streams — median
  |L̂−Lc|/Lc compared descriptively; expected: density gives you L̂ without
  any mechanism existing.

## Replication (X99, verification-only)

`replicate_v5.py` re-derives all five arm streams, all features/decisions and
the G5 gate arithmetic from the committed tau artifact + dose artifact on
X99; per-field bit-comparison, registered tolerance atol=1e-12. No registry,
no writes on X99.

## Halt rules

VAL FAIL any stratum → no dose. O8 VAL torus-probe ≤ 0.5 → report
O8-UNLEARNABLE, gates G5A vacuous (documented, not re-fit). G5C violation →
claims frozen pending erratum. No namespace re-draw after consumption, ever.

## DESIGN-AMENDMENT 1 — 2026-12-11 (written before any new seed consumed)

**Disclosure (verbatim outcome):** `run_v5_calib.py` attempt 1 completed and
VAL5 VERDICT = **FAIL**. Registered namespaces calib-v5-fit [1252000-1267999],
calib-v5-train [1268000-1271199], calib-v5-trainm [1271200-1272799],
calib-v5-val [1272800-1288799], calib-v5-valp [1288800-1290399] are CONSUMED.
Strata failures (40/40 O1 + 32/32 O8 out of band): O1 FPR = 0.9495-0.9630 in
all 8 cells; O8 FPR = 0.1465-0.1865 in all 8 cells; O2/O5 all 16 strata
in-band (0.0415-0.0565). Torus probe: O8 hit 1.000 at all E3/E5/E10 cells
(0.340-0.435 at E1 cells).

**Defect 1 (O1, transcription error):** the prereg text above says
"u = 2·max|x|; decide DETECT iff u <= tau (plane-calibrated q95)". The
registered v4 observer (v4_common.decide; calibration_tau_v4_attempt1,
VAL 56/56 PASS) calibrates O1 tau at the plane **q05** of u with the same
u <= tau rule — O1 is a support-CONTRACTION detector (clipped support well
below the plane range). q95 was my drafting error; with q95 the rule fires
on ~95% of plane streams. Corrected rule: **tau_O1 = q05 of plane-pool u**
(per n; per-cell keyed), decision rule u <= tau unchanged.

**Defect 2 (O8, design error):** the fixed p >= 0.5 decision rule for the
blind pooled learner is uncalibrated: with train hits 0.735/0.669, plane VAL
FPRs land at 14.7-18.7%, outside the registered band. Corrected rule:
**tau_O8|cell = q95 of p8 over the plane FIT pool** (per n, keyed per cell),
decision p8 >= tau_O8 — the same null-calibration convention as O2/O5/O7prime,
which restores the equal-alpha comparability that the paired gates assume.
p >= 0.5 is retained ONLY as the printed train diagnostic.

**Seed handling:** no new FIT/TRAIN seeds are drawn. The corrected taus are
computed by deterministically RE-READING the already-consumed FIT plane pool
(ns 1252000-1267999) — same seed values, same streams, no new noise draws,
pool never used in O8 training. TRAIN5/TRAIN5m models are kept as trained
(artifact sha 66f3889c88470ee4739e72dc0202803d66ed533c7fa2e16f6398963fb98f4cfa).
Attempt-2 validation draws NEW namespaces only: calib-v5-val2
[1290400-1306399] (plane VAL 2000 per cell) and calib-v5-valp2
[1306400-1307999] (torus probe 200 per cell). The attempt-1 tau artifact
(calibration_tau_v5.json, sha 66f3889c...) is superseded-with-disclosure;
attempt-2 writes calibration_tau_v5_attempt2{,_validated}.json. Attempt-1
VAL strata numbers remain in this block verbatim; the superseded artifact
stays on disk.

**Exploratory note (no gate impact):** at full 800-pool scale the O8m
torus-vs-WM contrast learner is at chance (train hit 0.517/0.545, FPR
0.460/0.450), unlike the QA smoke — consistent with the WM arm being
density-matched as constructed. G5C remains the registered adjudication.

All other v5 registrations (namespaces DOSE5 11400-27399, gates G5A-G5E,
statistics) unchanged.

## Pre-commitments

- Expected directions (NOT results): O8 ≈ O5 > O2 at hot cells; O1 beats O2
  (paired appendix: +27.5pp E3|n10000, +65.25pp E5|n1000); trap rates near 1
  for lattice observers on ENV-TRG; torus≡WM within noise.
- If O8 < O5 − 5pp: blind learned inference REFUTED at confirmatory grade →
  headline claim narrows to hand-built instrument upgrades. Either outcome is
  publishable in the ladder narrative.
