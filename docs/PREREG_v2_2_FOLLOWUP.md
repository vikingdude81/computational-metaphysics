# PREREG v2.2 — Follow-up: τ recalibration + event-attribution draw

Date: 2026-12-08 (written BEFORE any v2.2 seed is drawn).
Parent protocol: docs/PREREG_v2_AMENDMENT.md (v2.1). Statistic, observer classes,
grid (exp-linspace 1..32, 40 pts), sigma=2.0 all UNCHANGED from v2.1.

## Why
v2.1 registered results (docs/RESULTS_v2.1_2026-12-08.md) failed two gates as
stated, both plausibly attributable to τ estimation noise rather than physics:

1. H4a plane-null false positives: 5/20 at n=10000 (nominal 5%). The v2.1 τ at
   n=10000 came from R=500 null replicates — a 95% quantile estimate from 500
   draws has visible tail noise; the reported fpr_at_tau=0.05 was circular
   (empirical quantile of its own sample).
2. EF-gate misses at L1=16 and L1=24 (n=10000): detBx 3/20 with small median
   error. At L1=16 the wrap-event law predicts E = n·2Φ(−L/2σ) = 0.633
   events/sample-stream, so ~47% of seeds contain ≥1 genuine wrap event.
   Whether the 3/20 detections are event-driven or τ-tail noise is decidable
   only with per-seed event ground truth + a tighter τ.

## Part A — τ recalibration (calibration machinery, no hypothesis gates)
- New calibration seed namespace: >= 901000 (v2.1 namespace >=900000 archived;
  results/calibration_tau_v2.1_superseded.json keeps the old table).
- REPS: n=100:2000, n=1000:2000, n=10000:5000 (was 2000/1000/500).
- Statistic per replicate: max over axes of axis_stat (same rule as v2.1 detection()).
- QUALITY GATE QA1 (calibration machinery gate, not a finding): split each
  replicate pool in half; τ from half A; empirical FPR of half B at that τ
  must lie in [0.03, 0.07] for every (class,n) stratum. Fail => raise R and
  recalibrate again; recalibration is exploratory machinery, repeatable.
- The v2.2 table (results/calibration_tau.json, label NULL-CALIBRATION-v2.2)
  is FROZEN before any Part B seed is drawn.

## Part B — registered follow-up draw (one-shot)
Seed namespace: 300-319, drawn EXACTLY ONCE. Crash discipline as v2.1: crash
before any cell printed => namespace unconsumed; protocol change after partial
output => VOID + fresh namespace + disclosure.

Cell B1 (plane-null retry of H4a): kind=plane, L1=4.0, L2=5.0, class B,
n in {1000, 10000}, 20 seeds each. Detection via detection() with τ_v2.2(B,n).
GATE B1: false_pos <= 3/20 at BOTH n (binomial P(>=4 | p=0.05) = 0.0007,
P(>=3)=0.075; observed v2.1 failure was 5/20 at n=10000, P(>=5)=0.0026).

Cell B2 (event attribution at the EF boundary): kind=torus, L1=16.0, L2=5.0,
class B, n=10000, 20 seeds. For each seed record s_x (x-axis axis_stat),
L̂x (grid argmax), detection flag vs τ_v2.2(B,10000), and the WRAP-EVENT
GROUND TRUTH: class-B streams draw covering-space displacements as the first
rng draw (env.displacements via default_rng(seed)); events_x := count of
|i.i.d. displacement x| >= L1/2. (Reproducible bit-exactly by reseeding.)
GATE B2a (law-hard): seeds with events_x = 0 AND s_x >= τ => <= 1/20.
   (Wrap-event law: zero-event streams carry no lattice evidence; any
   zero-event detection is noise above a mis-estimated τ.)
GATE B2b (law-consistency, report + gate): median s_x among seeds with
   events_x >= 1 strictly greater than median s_x among seeds with events_x = 0.
REPORT (non-gating): mean events_x vs predicted E = n·2Φ(−L/2·16) = 0.633;
   per-seed table s_x vs events_x.

Cell B3 (control, no gate): same as B2 at L1=12.0 (E = 25 events/seed —
saturation regime) to show attribution machinery behaves in the known regime.

## Namespace bookkeeping
selftest 0-9; pilot 0-4; VOID v2 draw 100-119; registered v2.1 200-219
(CONSUMED); calibration v2.1 >=900000 (archived); calibration v2.2 >=901000;
follow-up registered 300-319; QA/smoke 800000+ only.

## Scorecard discipline
Scored verbatim against these frozen gates; any failure reported
REFUTED-AS-STATED with disclosures, no post-hoc threshold edits.

## Part A execution log (disclosures, written before Part B draw)
- Attempt 1 (namespace >=901000, R=2000/2000/5000): QA1 FAILED 1/15 strata —
  B|1000 cross-FPRs (0.072, 0.033), outside [0.03, 0.07]. Other 14 strata pass
  (max deviation 0.068/0.034). Diagnosis: split-half pools of 1000 give
  binomial sd ~0.007 at p=0.05, so the gate is ~3-sd tight at this R;
  quantile-of-half-A noise, not physics. Table preserved unmodified as
  results/calibration_tau_v2.2_attempt1_QA1FAIL.json and NOT used.
- Attempt 2 (frozen remedy "raise R", namespace >=902000):
  REPS n=100:2000, n=1000:8000, n=10000:5000. QA1 gate [0.03, 0.07] UNCHANGED.
  If attempt 2 fails any stratum: repeat remedy with R doubled, next namespace
  >=903000, each failure disclosed. Part B namespace 300-319 stays untouched
  until a QA1-clean table is frozen.
