# ChatGPT (6.3 Astra, high) — methodology review of Warp planning battery
Date: 2026-12-26. Lane: computational-metaphysics (hidden-identification).
Source: https://chatgpt.com/c/6b3034a1-d8b4-83e8-9354-67c173b8d6a2
Scope given: warp port commit history, calib/seed-registry code, fidelity
logs, v5 dose artifact, first planning artifact; batteries A/B described
(unsynced at review time). Verbatim transcript below. Actions taken against
it are in docs/WARP_BATTERY_2026-12-26.md addendum.

---


Show more
Worked for 5m 28s
ChatGPT said:

For the running jobs, keep each row’s seed, u, s2, s5, and validity flags if available. The eight counts only support the original cutoffs. If A and B share a registry, check their assigned intervals before relying on either run. The cited reserve() checks and rewrites JSON without a lock, so two concurrent writers can lose a reservation. I’ll include how to audit completed runs without drawing new seeds.

CM Warp planning battery — independent methodology review

Verdict — GO for exploratory planning. FREEZE WITH AMENDMENTS for the next confirmatory preregistration.

The GPU port is methodologically sound within its demonstrated scope. The most important finding from my review is that you can eliminate the planning-tau transfer problem entirely for O1, O2 and O5. Your existing implementation already provides the solution.

I inspected commits 1b75750 and 2a014ee, the calibration and environment implementations, the seed registry, both fidelity logs, the complete 16,000-row v5 artifact, the first planning artifact and the v6.1 adjudication.

The two running batteries and automatic namespace advancement were absent from the latest accessible commit. I reviewed those portions from your description. I generated no new experimental streams.

1. Planning-tau transfer — eliminate the unnecessary recalibration

This is the most consequential design correction.

In run_v5_calib2.py, the calibration pool is generated using:

Python
Run
x = arm_stream("plane", 1, n, base + i)

The resulting quantiles are copied across every E value sharing that n.

I verified the actual validated artifact.

Observer	n = 1,000	n = 10,000
O1	11.852446306	14.443107410
O2	0.0020872834	0.0001729177
O5	0.0035822012	0.0003532364

Every registered E has identical thresholds within each column.

The reason is structural.

The plane generator ignores L.
O1 depends only on the sample maximum.
O2 searches the fixed GRID40.
O5 searches the fixed GRIDC and refinement grid.
None receives the generating E or true L as an observer input.

Consequently,

𝑃
0
(
𝑇
𝑗
≤
𝑡
∣
𝐸
,
𝑛
)
=
𝑃
0
(
𝑇
𝑗
≤
𝑡
∣
𝑛
)
P
0
	​

(T
j
	​

≤t∣E,n)=P
0
	​

(T
j
	​

≤t∣n)

for these three observers.

Reuse the validated v5 attempt-2 thresholds at every new E, including fractional E. Explicitly register this extension in the next protocol. The new cells remain exploratory until prospectively registered.

This also prevents independently estimated thresholds from introducing artificial variation into the power curve.

How large is the original calibration problem?

For a continuous null distribution, the approximate standard deviation of the realized tail probability from empirical quantile calibration is

SE
⁡
(
𝛼
^
)
≈
𝛼
(
1
−
𝛼
)
𝑚
.
SE(
α
)≈
m
α(1−α)
	​

	​

.

I independently calculated the corresponding order-statistic ranges.

FIT pool	Expected tail count	FPR SE	Approx. 95% realized FPR range
2,000	100	0.487 pp	4.09–5.99%
8,000	400	0.244 pp	4.53–5.49%
32,000	1,600	0.122 pp	4.76–5.24%

These are order-statistic calibration ranges. NumPy's interpolated quantile convention introduces a small distinction.

At 8,000 evaluation repetitions and 80% power, ordinary Monte Carlo SE is approximately 0.447 pp. Your 2,000-row calibration uncertainty is already comparable on the probability scale.

More importantly, its effect on power depends on the local density ratio:

Var
⁡
(
𝜋
^
)
≈
𝜋
(
1
−
𝜋
)
𝑁
+
(
𝑓
1
(
𝜏
)
𝑓
0
(
𝜏
)
)
2
𝛼
(
1
−
𝛼
)
𝑚
.
Var(
π
)≈
N
π(1−π)
	​

+(
f
0
	​

(τ)
f
1
	​

(τ)
	​

)
2
m
α(1−α)
	​

.

Near a steep frontier, the second term can dominate.

Independent FIT and evaluation pools prevent direct evaluation leakage. They do not eliminate finite-calibration bias or instability.

My recommendation
Existing observers: inherit frozen v5 thresholds by n.
New composite observers: use fresh, substantially larger calibration pools.
Sensitivity analysis: jointly bootstrap the FIT rows across observers, recompute thresholds and rescore retained evaluation statistics.
Avoid Weibull fitting and isotonic smoothing unless a separate theoretical argument establishes their validity.

At the GPU throughput you now have, introducing a parametric tail model buys little and creates another assumption requiring defense.

2. Composite rules — choose (a), implemented through (c)

I reconstructed the joint decisions directly from all 3,200 original v5 plane rows, pooling E within n under the invariant null.

Independent reconstruction — exploratory reanalysis of v5
Rule	n = 1,000	n = 10,000
O1	5.94%	4.63%
O2	5.94%	4.69%
O5	5.63%	5.19%
O1 ∪ O5	7.69%	6.50%
O1 ∩ O5	3.88%	3.31%
Majority of three	4.81%	4.00%

The O1/O5 binary correlations were approximately 0.650 and 0.660.

Your dependence intuition is correct. The unadjusted union still incurs substantial alpha inflation. At n=1,000, its observed false-positive rate is approximately 54% above the nominal target.

For comparison, the original torus E3 results yield:

Rule	n = 1,000	n = 10,000
O1	92.00%	89.25%
O5	80.25%	77.75%
O1 ∪ O5	98.75%	96.00%
Majority	88.75%	80.75%

That union gain is interesting. Its scientific value depends on how much survives calibration at equal size.

Recommended confirmatory architecture

Treat the composite as a new observer with its own calibrated decision statistic.

Orient the three continuous statistics so larger values indicate stronger evidence of detection.

Transform them into comparable null-percentile scores using a frozen reference pool.

𝑍
1
=
1
−
𝐹
0
,
𝑢
(
𝑢
)
,
𝑍
2
=
𝐹
0
,
2
(
𝑠
2
)
,
𝑍
5
=
𝐹
0
,
5
(
𝑠
5
)
Z
1
	​

=1−F
0,u
	​

(u),Z
2
	​

=F
0,2
	​

(s
2
	​

),Z
5
	​

=F
0,5
	​

(s
5
	​

)

Define the candidate composite before confirmatory calibration.

Composite	Continuous statistic
O1/O5 union	
max
⁡
(
𝑍
1
,
𝑍
5
)
max(Z
1
	​

,Z
5
	​

)
O1/O5 AND	
min
⁡
(
𝑍
1
,
𝑍
5
)
min(Z
1
	​

,Z
5
	​

)
Majority	
median
⁡
(
𝑍
1
,
𝑍
2
,
𝑍
5
)
median(Z
1
	​

,Z
2
	​

,Z
5
	​

)
Calibrate the resulting scalar statistic on an independent plane CAL pool, retaining the within-stream dependence structure.
Validate on fresh plane VAL streams.
Freeze the resulting threshold before confirmatory DOSE.

This is a simulation-based max-T approach for the union. Direct simulation under your known plane null makes permutation machinery unnecessary.

Option (b) is acceptable for descriptive characterization. It cannot support a claim of superior power at matched 5% FPR without further calibration.

Specify what alpha control means

There are two defensible guarantees.

Marginal control: the detector achieves approximately 5% FPR averaged over calibration realizations.
High-confidence conditional control: the frozen detector's population FPR is at most 5% with a specified confidence over calibration draws.

The distinction is established in the conformal calibration and Neyman–Pearson classification literature. 
gsb.stanford.edu
+1

For the stronger guarantee, I calculated that with 8,000 independent calibration scores, an ascending order statistic of rank 7,633, using strict exceedance, bounds the probability of exceeding 5% population FPR at approximately 4.63%, under the usual independent calibration assumptions.

That comes at a conservative power cost. For comparing observers, I would prioritize matched nominal size, independent validation and disclosure of realized FPR for every comparator.

The eight-pattern histogram has one important limitation

It is sufficient for evaluating every Boolean rule over the existing binary decisions.

It cannot reconstruct:

Alternative thresholds.
Alpha-matched composite power.
ROC curves.
Calibration-uncertainty propagation.
Continuous max-T or median statistics.

Retain the raw u, s2, s5, validity flags and seed per row.

At three float64 statistics per row, even 400,000 rows require only 9.6 MB for the statistics themselves.

That is an exceptionally cheap preservation decision.

3. Frontier densification — GO, with a more interesting target

I would retain Battery A. It has greater scientific potential than uniformly tightening every registered cell.

However, your first planning results suggest that the description of E1 as the steepest region needs refinement.

O1 has an analytically identifiable transition

Your registered dosage law is

𝐿
(
𝐸
,
𝑛
)
=
2
𝜎
Φ
−
1
(
1
−
𝐸
2
𝑛
)
.
L(E,n)=2σΦ
−1
(1−
2n
E
	​

).

O1 detects when

2
max
⁡
𝑖
∣
𝑋
𝑖
∣
≤
𝜏
1
.
2
i
max
	​

∣X
i
	​

∣≤τ
1
	​

.

Because all torus observations lie inside the fundamental domain, O1 becomes a deterministic detector whenever

𝐿
(
𝐸
,
𝑛
)
≤
𝜏
1
.
L(E,n)≤τ
1
	​

.

Therefore the saturation boundary is

𝐸
∗
=
2
𝑛
Φ
(
−
𝜏
1
2
𝜎
)
.
E
∗
	​

=2nΦ(−
2σ
τ
1
	​

	​

).

Using your actual registered thresholds, I obtain:

n	O1 saturation boundary
1,000	E = 3.04546
10,000	E = 3.05281

I also evaluated the wrapped-Gaussian probability analytically, without generating experimental streams.

E	Predicted O1 torus power, n=1,000	Predicted O1 torus power, n=10,000
1.0	6.38%	6.40%
1.5	9.64%	9.65%
2.0	17.32%	17.25%
2.5	36.76%	36.40%
2.75	56.85%	56.14%
2.9	75.23%	74.20%
3.0	91.37%	90.05%
3.1	100%	100%

Your actual planning E3 rates of 91.68% and 90.56% agree closely.

The most informative O1 frontier is approximately E2.5–E3.1.

There is an additional subtlety here. At the exact theoretical 5% plane cutoff, the saturation boundary would be approximately E2.991 and E2.995 respectively. O1 would consequently detect every bounded E3 stream.

Your empirical v5 calibration moves this boundary slightly above E3, producing substantial changes in observed detection probability.

That is a concrete demonstration of why independently refitting 2,000-row planning thresholds could distort this battery.

O2 presents a different scientific opportunity

Your first planning artifact already shows:

Torus	E1	E3	E5	E10
O2, n=1,000	15.00%	76.04%	39.84%	100%
O2, n=10,000	9.40%	60.80%	93.40%	95.20%

The nonmonotonicity makes isotonic pooling particularly inappropriate for O2.

I calculated where the generating L crosses GRID40 candidate values.

n	Relevant GRID40 crossings in E
1,000	1.003, 2.613, 5.887
10,000	0.851, 3.239, 10.030

This supplies an independent geometric explanation worth investigating for O2's irregular power. The crossings alone do not establish causation.

Recommended allocation

Finish A and B as exploratory runs with their disclosed configurations. For the next allocation, prioritize:

E2.5–E3.25 for resolving the support-detection transition.
Points immediately surrounding theoretically identified GRID40 crossings.
Existing registered hot cells for matched-alpha composite comparisons.
Additional depth at saturated cells only where an explicit equivalence or error-bound objective requires it.

At 4,000 repetitions, the worst-case ordinary 95% Monte Carlo half-width is approximately 1.55 pp. At 8,000 it is 1.10 pp.

That difference is relatively modest compared with the information gained by resolving the transition.

I would make the next scientific question the separation of support-driven detection, grid discretization and refined-likelihood detection across the frontier. That is a stronger contribution than finding whichever Boolean combination achieves the highest raw hit rate.

4. Planning hygiene — four concrete vulnerabilities
4.1 The registry is insufficiently protected against concurrent writers

Severity — BLOCKING for concurrent execution.

In v3_common.py, reserve() performs a read, overlap check, temporary-file write and os.replace().

The replacement is atomic. The complete read-check-update operation is unprotected.

Two simultaneous processes can read the same registry state and both pass their collision checks. They also share the same temporary filename.

For the currently running batteries, reconcile their artifact seed intervals against one another and the canonical registry.

I checked all 155 entries in the committed registry and found zero overlapping intervals. All 40 first-battery intervals have matching consumed reservations.

Required amendments:

Single authoritative registry writer or transactional locking.
Reserve complete battery ranges before stream generation.
Advance past the maximum of all reserved, consumed and voided intervals.
Use unique run identifiers for consumption updates.
Refuse automatic historical reinitialization if an established production registry disappears.

The cited Warp commit still uses PLAN_NS + idx * reps, so I cannot independently certify the newer auto-advance implementation.

4.2 The fidelity gate currently reports failure without enforcing it

Severity — HIGH.

warp_cm.py prints the mismatch and flip counts. It does not exit unsuccessfully when those counts are nonzero.

I would require a machine-readable PASS artifact containing:

Exactly 16,000 expected rows.
Zero statistical mismatches.
Zero decision flips.
Explicit finite-value and invalid-fit agreement.
Reference artifact and threshold hashes.
Device, driver, Warp and NumPy versions.
Kernel and engine hashes.

Planning should refuse execution without a matching PASS record.

Your existing evidence demonstrates excellent agreement for the queried statistics and decisions. It does not establish equality of every intermediate likelihood, Lhat or arbitrary future statistic. The current verifier calculates Lhat without comparing it.

4.3 The existing McNemar implementation breaks at larger sample sizes

Severity — HIGH if inherited by Battery B or the new prereg.

I tested the actual implementation in v5_common.py.

Discordant counts	Existing implementation
600 / 500	OverflowError
542 / 550	OverflowError
1,200 / 0	Floating-point underflow to zero

The direct combination sum was adequate at the historical 400-repetition scale.

Replace it before using the larger battery for inferential comparisons.

This uses SciPy's exact binomial test. 
SciPy v1.18.0 Manual

Also preserve the distinction between paired comparisons of observers on identical streams and independent comparisons between environment arms.

4.4 Deterministic replay requires a narrower claim

Severity — HIGH for archival interpretation.

AMENDMENT 3 explicitly relied on the original A4 outcomes having never been observed. Your fidelity verification deliberately revisits previously observed outcomes.

That is legitimate engineering verification. The broader assertion that identical seeds eliminate all cherry-picking opportunities is too strong.

Identical seeds prevent selection through redrawing streams. They leave opportunities for selecting observers, thresholds, endpoints, reporting subsets and analysis methods.

The original evidence status must follow every deterministic replay.

Proposed preregistration language

Exploratory planning and evidentiary separation

All observations generated under a PLANNING namespace, including raw streams, derived statistics, fitted thresholds, decision vectors, joint histograms, aggregates and deterministic re-derivations, are permanently classified as exploratory. Their designation follows the originating observations irrespective of subsequent processing, storage location, observer definition or registration date.

Planning results may inform prospective hypotheses, observer selection, dose placement, sample-size determination and decision-rule specification. Such use must be disclosed in the design rationale. No planning observation may contribute to a confirmatory effect estimate, confidence interval, hypothesis test, validation gate or replication claim.

Confirmatory observer definitions, inherited calibration artifacts, calibration procedures, endpoints, contrasts, multiplicity corrections, stopping rules, sample sizes, execution manifests and namespace allocations shall be frozen before generation of the corresponding fresh confirmatory observations.

Previously registered calibration artifacts may be inherited only when explicitly identified by hash and justified by the unchanged null distribution and observer specification.

Deterministic re-derivation preserves the evidentiary classification of its source observations and contributes zero additional independent observations. All attempted runs, including interrupted, failed and invalidated runs, remain recorded.

Planning-derived selection of a preferred composite rule shall be evaluated on independent confirmatory observations. Any subsequent selection among multiple confirmatory candidates requires the registered family-wise error procedure.

I would enforce this through artifact provenance checks in the confirmatory scorer as well as prose.

5. First planning battery — independent findings check

I recomputed the comparison between the committed planning artifact and the original v5 dose.

Reported finding	Independent result
40 cells × 2,500	Confirmed
153 seconds	Confirmed
All plane FPRs in band	Confirmed
30 plane FPR cells	24, calculated as 8 × 3
Observed plane FPR range	4.64–5.64%
Maximum absolute difference	4.81 pp across 120 comparisons
O5 WM advantage collapse	Confirmed
O2 WM advantage reversal	Confirmed

The 30-versus-24 discrepancy is bookkeeping. The maximum difference rounds to 4.8 pp.

G5C interpretation

Using independent-sample Newcombe intervals on the new planning counts:

E3, n=10,000	Registered WM − torus	Planning WM − torus	Planning descriptive 95% CI
O5	+7.50 pp	−0.04 pp	[−2.22, +2.14] pp
O2	+1.25 pp	−0.36 pp	[−3.07, +2.35] pp

The O5 difference is literally one detection across two groups of 2,500.

Your interpretation is appropriately conservative if expressed as follows:

The exploratory high-repetition battery produced no material O5 detection-rate separation at E3|n10000. This observation is consistent with the registered v6.1 G6A adjudication. The original v5 G5C violation and its associated erratum remain unchanged.

Two qualifications matter.

O7′ was the second original G5C violator. This Warp battery does not evaluate it.
The new observations do not isolate numerical approximation as the cause of the historical offset.

The existing v6.1 adjudication remains the stronger evidentiary basis.

One additional archival correction surfaced during review. The v5 results document says every dose-plane stratum was in-band, although its own table includes two 6.75% entries. The separate registered calibration validation PASS remains unaffected.

Final freeze decision
Component	Verdict
Warp statistical port	GO within verified scope
First planning battery	GO with reporting corrections
A — frontier densification	GO WITH AMENDMENT
B — joint-rule exploration	GO WITH AMENDMENT
Per-E planning recalibration	REMOVE for O1/O2/O5
Unadjusted union as confirmatory superiority claim	NO-GO
Independently calibrated composite	GO
Concurrent namespace allocation	BLOCK pending safeguards
New confirmatory prereg	FREEZE WITH AMENDMENTS

The most promising result here is the analytically predictable O1 saturation boundary alongside the irregular GRID40 response. Together, they give you a way to separate the information supplied by support contraction from the representational limitations of the observer.

That is directly relevant to the original computational-metaphysics question. How much apparent discovery is attributable to the structure of the world, and how much is attributable to the geometry and calibration of the instrument observing it?


