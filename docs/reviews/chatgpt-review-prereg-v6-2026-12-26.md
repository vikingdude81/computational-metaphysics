# ChatGPT pre-lock methodology review of PREREG_v6 DRAFT (2026-12-26)

Lane: hermes/curious-lemur; session https://chatgpt.com/c/6b304564-8cfc-83e8-b225-a94ad9904f64
Model label shown in UI: "6.3 Astra Extra High". Reviewed repo head 6738ed5.
Prompt targets A1-A6 as sent. Verdict: BLOCKER pending amendments.
Verbatim transcript of the consolidated review (formula layout artifacts are
UI-rendering noise; numbers intact). All factual claims re-verified locally:
VAL5 reservation gaps CONFIRMED (see ledger correction
docs/LEDGER_CORRECTION_2026-12-26.md); planning high-water = 4,752,255
CONFIRMED; do_plan cursor regression CONFIRMED+FIXED; 50-cell confirmatory
grid CONFIRMED (v6 draft prose arithmetic wrong, code enumeration right);
BU trap saturation CONFIRMED from v5 registered artifact (O5 = 100% all BU
cells); trunc_gauss incremental trap numbers reproduced independently below.

PREREG v6 — Independent adversarial methodology review

Verdict — BLOCKER. Do not freeze or reserve confirmatory namespaces yet.

The composite is a legitimate candidate for promotion. However, the draft contains three independent blockers, any one of which warrants amendment before execution.

G6C is effectively guaranteed to fail under the existing decision rules.
The equal-α dominance claim is mathematically incompatible with the strictly nested construction under the specified continuous distributions.
The seed ledger contains two separate counting errors, and the historical registry understates actual v5 calibration consumption.

The good news is that computational power is largely adequate, the frozen thresholds transfer correctly, and the planning result survives independent re-derivation.

Review basis

Reviewed repository head 6738ed5, including all four requested files and the supporting calibration, environment, registry and planning implementations.

I independently reconstructed Battery B using its already-consumed planning namespaces, including the ten original planning threshold pools, and then rescored the same streams using the frozen v5 thresholds.

Independent verification	Result
Planning calibration rows re-derived	20,000
Planning evaluation rows re-derived	400,000
Published eight-pattern histograms reproduced	50/50
Histogram count discrepancies	0
Fresh confirmatory seeds consumed	0

The reproduction establishes aggregate agreement with the published histograms. The committed planning artifact does not contain enough raw information to establish per-row agreement independently.

All replay findings below remain EXPLORATORY-PLANNING.

Consolidated scorecard
Target	Verdict	Principal finding
A1 — G6B power	OK	1,100 is sufficient for the existing gate. Two E4 cells have essentially no measurable gain.
A2 — Anti-concordance	FOLLOW-UP	Mathematical invariant. Retain as implementation integrity and replace its scientific role.
A3 — G6A calibration	FOLLOW-UP	6,000 is adequate for empirical containment but weak for formal ceiling certification.
A4 — FIT reuse	OK	Clean conditional validation if FIT remains diagnostic and thresholds remain frozen.
A5 — Seed arithmetic	BLOCKER	Actual grid requires 99,000 dose rows. Historical registry also omits 24,000 consumed seeds.
A6 — Additional defects	BLOCKER	G6C is effectively impossible, equal-α claim is invalid, and runner/provenance amendments are required.
A1. G6B prospective power

Verdict — OK for the currently specified significance gate.

The premise that all eight primary comparisons have approximately +5 to +9 pp advantage is incorrect.

The committed histogram contains two zero-gain primary cells and two approximately +2.3 pp cells.

More importantly, Battery B used separately fitted planning thresholds, including at the integer E values. The planning artifact explicitly records all ten planning pools. This is also acknowledged in the updated Warp implementation.

I therefore calculated power using both the original histogram and the frozen-threshold replay.

A1.1 Exact test reduction

Define the incremental detection event

𝐷
=
1
{
𝑂
1
=
1
,
 
𝑂
2
=
1
,
 
𝑂
5
=
0
}
.
D=1{O
1
	​

=1, O
2
	​

=1, O
5
	​

=0}.

This is pattern 3 in the published eight-pattern histogram.

With the nested composite,

𝐶
−
𝑂
5
=
𝐷
.
C−O
5
	​

=D.

Let 
𝑞
=
𝑃
(
𝐷
=
1
)
q=P(D=1), and let 
𝐾
K denote the number of incremental detections among 
𝑁
N independent streams.

Then

𝐾
∼
Binomial
⁡
(
𝑁
,
𝑞
)
.
K∼Binomial(N,q).

The registered two-sided exact McNemar calculation, with discordance 
(
𝐾
,
0
)
(K,0), reduces to

𝑝
M
c
N
=
min
⁡
(
1
,
2
1
−
𝐾
)
p
McN
	​

=min(1,2
1−K
)

for positive 
𝐾
K.

The Bonferroni threshold is

𝛼
𝐵
=
0.05
8
=
0.00625.
α
B
	​

=
8
0.05
	​

=0.00625.
Positive discordances	Exact two-sided p	Verdict
7	0.015625	Fail
8	0.0078125	Fail
9	0.00390625	Pass
10	0.001953125	Pass

Nine incremental detections suffice, corresponding to an observed gain of only 0.8182 pp at 1,100 repetitions.

The prospective power calculation is therefore exactly

Pr
⁡
(
win
∣
𝑞
,
𝑁
)
=
1
−
𝐹
B
i
n
o
m
i
a
l
(
8
;
𝑁
,
𝑞
)
.
Pr(win∣q,N)=1−F
Binomial
	​

(8;N,q).

This calculation assumes independent streams, frozen thresholds, correct nesting and fixed population effect sizes.

A1.2 Independent primary-cell replay

All counts below have denominator 8,000.

Environment	E	n	Original gain count	Frozen gain count	Frozen gain	Power at 1,100
Torus	3	1,000	437	631	+7.8875 pp	≈100%
WM	3	1,000	408	620	+7.7500 pp	≈100%
Torus	3	10,000	715	743	+9.2875 pp	≈100%
WM	3	10,000	746	775	+9.6875 pp	≈100%
Torus	4	1,000	0	0	0.0000 pp	0% plug-in
WM	4	1,000	0	0	0.0000 pp	0% plug-in
Torus	4	10,000	183	184	+2.3000 pp	99.9947%
WM	4	10,000	185	190	+2.3750 pp	99.9971%

E3 is actually the strongest part of the primary grid. E4 at n=1,000 is the problematic region.

The frozen-threshold replay also strengthens the E3 result considerably at n=1,000.

A1.3 Power sensitivity
True incremental gain	Power at 1,100	Reps for ≥90% power
0.30 pp	0.68%	4,330
0.50 pp	10.51%	2,597
1.00 pp	76.94%	1,297
1.25 pp	93.11%	1,038
1.50 pp	98.39%	864
2.00 pp	99.95%	648
5.00 pp	≈100%	258
9.00 pp	≈100%	142

The 90%-power detectable effect at 1,100 is approximately 1.179 pp.

For each E4|n1000 cell with zero gains in 8,000 planning observations, the one-sided exact 95% upper bound is

𝑞
𝑈
=
1
−
0.05
1
/
8000
=
0.0003744.
q
U
	​

=1−0.05
1/8000
=0.0003744.

That is 0.03744 pp.

Even at that upper bound, the probability of satisfying G6B with 1,100 repetitions is approximately 
6.3
×
10
−
10
6.3×10
−10
.

I would not increase repetitions to rescue these cells.

A1.4 Joint gate power

Assuming independent cell blocks and treating replay estimates as prospective population rates:

Planning basis	Probability of ≥6/8 wins
Original Battery B thresholds	99.9893%
Frozen v5 thresholds	99.9918%

These are conditional planning projections. They exclude G6A and G6C and do not integrate uncertainty in estimated planning effects.

The practical implication is important. The six-of-eight gate is effectively an all-six gate over the six responsive cells. It has virtually no tolerance for a failure in those cells.

A1.5 Recommended amendment

Keep 1,100 if retaining the existing significance-only gate.

However, I recommend replacing the significance-only criterion with a minimum meaningful gain, as described under A2. That version warrants additional repetitions.

A2. Zero anti-concordance anywhere

Verdict — FOLLOW-UP. Scientifically vacuous, computationally useful.

The draft states that C must demonstrate monotonicity on real streams.

That is already guaranteed by Boolean logic.

𝑂
5
=
1
  
⟹
  
𝐶
=
1
O
5
	​

=1⟹C=1

for every possible input vector and every possible environment.

Consequently,

𝑃
(
𝑂
5
=
1
,
𝐶
=
0
)
=
0.
P(O
5
	​

=1,C=0)=0.

No sample size can provide additional scientific evidence for this proposition.

The corresponding requirement in v5 was materially different. O1 and O2 were distinct decision rules without a nesting guarantee. Their observed discordance was an empirical property.

A2.1 Retain the invariant as QA

For every row across calibration, confirmatory, exploratory and replication paths, require

Also independently reconstruct composite counts from the eight-pattern histogram.

Require

𝑁
𝐶
=
𝑁
𝑂
5
+
𝑁
p
a
t
t
e
r
n
 
3
.
N
C
	​

=N
O5
	​

+N
pattern3
	​

.

Any violation should produce INVALID EXECUTION / INTEGRITY FAILURE, with a documented investigation.

It should not be interpreted as a scientific failure of the composite.

A2.2 Replace the scientific clause with an effect-size requirement

My preferred minimum meaningful improvement is 1.0 pp, subject to your scientific judgment before freeze.

For each primary cell, test

𝐻
0
:
𝑞
≤
0.01
H
0
	​

:q≤0.01

against

𝐻
1
:
𝑞
>
0.01.
H
1
	​

:q>0.01.

Use an exact one-sided binomial test with Bonferroni correction over eight primaries.

This test is directly appropriate because 
𝐷
D is a Bernoulli incremental detection event.

The registered exact McNemar calculation can remain a secondary reported statistic.

Prospective power for this stronger gate
Reps per primary	Minimum gain count	Power at 2.30 pp	Power at 2.375 pp	Joint ≥6/8 power
1,100	21	83.26%	86.95%	72.39%
1,300	24	88.47%	91.48%	80.93%
1,500	26	94.47%	96.24%	90.92%
1,800	30	97.41%	98.40%	95.85%
2,000	33	98.21%	98.95%	97.18%

Again, joint power assumes independent cells and frozen replay rates.

Recommendation — 1,500 repetitions for the eight primary cells, with 1,800 preferred if computationally inexpensive.

Require at least one established gain in each of the four environment-by-n combinations, in addition to six total wins. This prevents a nominal promotion that entirely misses one environment/sample-size combination.

A stronger gate is worthwhile here because the original test is exceedingly easy to satisfy at the observed gains.

A3. G6A plane-FPR containment

Verdict — FOLLOW-UP for empirical containment. BLOCKER if interpreted as equal-α certification.

A3.1 Frozen-threshold replay

The planning-threshold discrepancy matters. The original Battery B FPR band does not directly describe the registered-rule candidate.

The following are the independent replay results using the actual frozen v5 thresholds.

E	C FPR, n=1,000	C FPR, n=10,000
1	5.7250%	5.8000%
2	4.9125%	5.5500%
3	4.9500%	6.3500%
4	4.9750%	6.1500%
5	5.3125%	5.8000%

All ten frozen-threshold planning cells remain inside [3.5%, 6.5%].

This is an encouraging result.

Because the plane generator is E-invariant and the frozen thresholds are identical across E, pooling the five independent plane cells within each n is justified for prospective planning.

Metric	n=1,000	n=10,000
Independent plane streams	40,000	40,000
O5 detections	1,902	1,975
C detections	2,070	2,372
O5 FPR	4.7550%	4.9375%
C FPR	5.1750%	5.9300%
Additional false positives	168	397
Absolute FPR increase	+0.4200 pp	+0.9925 pp
Relative FPR increase	+8.83%	+20.10%

This is the central distinction the claim ceiling currently misses.

The composite appears plausibly calibrated to the proposed broad acceptance band. Its false-positive probability is nevertheless demonstrably higher than O5 in planning.

A3.2 Is 6,000 sufficient?

The binomial standard error is

𝑆
𝐸
=
𝑝
(
1
−
𝑝
)
6000
.
SE=
6000
p(1−p)
	​

	​

.
True FPR	SE
5.0%	0.2814 pp
6.0%	0.3066 pp
6.4%	0.3160 pp
6.5%	0.3183 pp

The draft's approximately 0.26 pp estimate is slightly optimistic.

The empirical acceptance region is exactly

210
≤
𝐾
≤
390.
210≤K≤390.

Its operating characteristics are as follows.

True FPR	Probability of empirical band PASS
3.5%	50.97%
4.0%	97.94%
5.0%	99.99999%
5.5%	99.96%
5.93%	96.97%
6.0%	95.00%
6.2%	83.91%
6.4%	63.67%
6.5%	51.35%
6.6%	39.01%
7.0%	6.66%

Under the frozen replay estimates, the joint empirical G6A pass probability is approximately 96.97%.

That is adequate for a replication-style empirical acceptance gate.

The problem is that an observer whose true FPR is already 6.6% still has approximately a 39% chance of passing. Consequently, passing this gate cannot establish population-level containment with conventional confidence.

A3.3 Band versus ceiling

The two boundaries serve different scientific purposes.

The upper boundary protects against excessive false-positive probability.
The lower boundary protects against a materially conservative detector being presented as operating near nominal α.

For comparison against a frozen O5 rule, the upper boundary is the more consequential one.

I recommend a formal one-sided ceiling test

𝐻
0
:
𝑝
𝐶
≥
0.065
,
𝐻
1
:
𝑝
𝐶
<
0.065.
H
0
	​

:p
C
	​

≥0.065,H
1
	​

:p
C
	​

<0.065.

Require both n strata to pass.

At 6,000 repetitions, using the exact one-sided 5% binomial test, the largest passing count is 358, corresponding to 5.9667%.

If retaining formal two-sided containment through two one-sided tests, the exact acceptance region becomes

235
≤
𝐾
≤
358.
235≤K≤358.

The joint requirement across n is an intersection-union decision. Testing each component at 5% controls the overall conjunction at 5%. Separate simultaneous confidence statements would require their own multiplicity convention.

Power consequences
VAL reps per n	Formal upper-ceiling power at 5.93%	At 6.00%
6,000	56.18%	47.07%
12,000	82.24%	72.56%
16,000	90.74%	82.88%
20,000	95.39%	89.67%
25,000	98.10%	94.58%
A3.4 Recommended amendment

I would choose one of these two expressly defined contracts.

Contract	Reps per n	Licensed conclusion
Preserve v5-style empirical band	6,000	Observed validation FPR lies inside the registered band
Formal population ceiling	16,000–20,000	Evidence that the conditional population FPR is below 6.5%

My preference is 20,000 per n with an exact one-sided ceiling, retaining the lower band as a descriptive calibration diagnostic.

Also report O5 on the identical VAL streams and give an exact binomial confidence interval for the incremental plane false-positive event 
𝐷
D.

Do not infer equal α merely because both observers pass their individual bands.

A4. Deterministic FIT re-derivation

Verdict — OK.

The proposed split is methodologically clean with the stated restrictions.

The consumed FIT5 pool is

1,252,000–1,267,999

with 8,000 plane streams per n.

The attempt-2 calibration implementation already establishes the deterministic re-read precedent.

The relevant distinction is between deterministic reuse and statistical independence.

The FIT pool participated in selecting the constituent thresholds. Consequently, C's FIT-side FPR is an in-sample diagnostic. It cannot provide independent evidence for calibration.

The fresh VAL pool provides that independent evidence.

Required wording

FIT5 re-derivation is an in-sample diagnostic conditional on the previously frozen constituent thresholds. It contributes no observations to G6A, no independent calibration evidence, and no selection or modification of the registered composite, thresholds, validation sample size, acceptance margins or primary cells after freeze.

Additional conditions:

Pin the original FIT namespace mapping.
Pin all constituent thresholds before the preview.
Do not pool FIT and VAL observations.
Do not invoke a second VAL attempt if the first fails.
Disclose any exploratory rule selection informed by FIT before registration.
Any subsequent rule modification constitutes a new version requiring fresh validation.

One qualification to AMEND-3 is worth stating explicitly. Identical seeds eliminate redraw-based cherry-picking. They do not eliminate analytical selection among alternative rules evaluated repeatedly on those same streams.

That risk is controlled by freezing the rule before independent validation.

A5. Namespace arithmetic and registry integrity

Verdict — BLOCKER.

There are more bookkeeping defects than the single discrepancy identified in the request.

A5.1 The confirmatory grid is actually 50 cells

The draft specifies

Five environments.
Five confirmatory E values.
Two n values.

Therefore,

5
×
5
×
2
=
50.
5×5×2=50.

The draft's 100-cell count double-counts n. Its expression 5×10×2 apparently treats the ten E-by-n combinations as ten E values and multiplies by n a second time.

The frontier count is correct.

Component	Cells	Reps	Rows
Confirmatory	50	1,100	55,000
Frontier	20	2,200	44,000
Total	70		99,000

The correct contiguous DOSE6 namespace for the actual written design is therefore

27,400–126,399 inclusive.

For completeness:

Interpretation	Required rows	Inclusive namespace
Currently quoted namespace	144,000	27,400–171,399
Draft's erroneous 100-cell ledger	154,000	27,400–181,399
Actual enumerated design	99,000	27,400–126,399
Recommended 1,500 reps on eight primaries only	102,200	27,400–129,599
Recommended 1,800 reps on eight primaries only	104,600	27,400–131,999

The last two retain 1,100 repetitions for the other 42 confirmatory cells and 2,200 for the 20 frontier cells.

A5.2 CAL6-VAL also contains an arithmetic mismatch

The proposed interval

1,308,000–1,323,999

contains 16,000 seeds.

Two strata at 6,000 repetitions require 12,000.

VAL reps per n	Total seeds	Correct inclusive range
6,000	12,000	1,308,000–1,319,999
8,000	16,000	1,308,000–1,323,999
16,000	32,000	1,308,000–1,339,999
20,000	40,000	1,308,000–1,347,999

The originally quoted range is sufficient with unused slack. Such slack should either be explicitly quarantined or removed.

I prefer exact enumeration.

A5.3 Historical v5 calibration registry defect

This is a newly identified provenance defect requiring an append-only correction.

Both calibration runners reserve

where

That reserves 4,000 seeds.

Both runners then iterate over eight E-by-n cells, assigning 2,000 streams to each, consuming 16,000 seeds.

Relevant implementations:

Attempt 1, run_v5_calib.py
Attempt 2, run_v5_calib2.py

The current seed registry reflects the shorter reservations.

Required historical corrections
Calibration	Currently recorded consumed	Actually consumed	Missing consumed interval
Attempt 1 VAL5	1,272,800–1,276,799	1,272,800–1,288,799	1,276,800–1,288,799
Attempt 2 VAL5	1,290,400–1,294,399	1,290,400–1,306,399	1,294,400–1,306,399

Total unrecorded historical consumption — 24,000 seeds.

I recommend two explicitly named append-only backfill entries.

The complete intended historical allocation should read as follows.

Historical namespace	Inclusive range
FIT5	1,252,000–1,267,999
TRAIN5	1,268,000–1,271,199
TRAIN5m	1,271,200–1,272,799
VAL5	1,272,800–1,288,799
VAL5p	1,288,800–1,290,399
VAL5 attempt 2	1,290,400–1,306,399
VAL5p attempt 2	1,306,400–1,307,999

I found no overlap between the missing tails and the proposed v6 starts.

This is a registry completeness defect. I found no evidence that it invalidates the executed v5 statistics.

Preserve the original artifacts and hashes. Publish a dated ledger correction explaining the reservation-versus-consumption discrepancy.

A5.4 Planning namespace discrepancy

The draft and Warp report give a planning high-water mark of 4,656,255.

The committed artifact and registry establish a different boundary.

Battery B component	Inclusive range
Planning threshold pools	4,332,256–4,352,255
Evaluation rows	4,352,256–4,752,255

The correct current planning high-water mark is 4,752,255.

The draft understates the occupied upper boundary by 96,000 seeds.

A5.5 Required ledger invariant

Before any RNG initialization, generate the complete execution ledger and require

Apply the contiguity assertion separately to each contiguous namespace family.

Then perform overlap checking and reservation under a single registry transaction.

The current reserve() implementation provides atomicity for one interval per call. It does not independently guarantee all-or-none reservation of a multi-block execution manifest.

A6. Additional methodological defects

Verdict — BLOCKER.

A6.1 G6C is effectively guaranteed to fail

This is the most immediate execution blocker.

The draft requires

C's bounded_uniform trap rate ≤ 0.50 per cell

The registered v5 results show O5 firing at 100% in every bounded_uniform cell.

The independent replay confirms the same behavior across the complete proposed confirmatory grid.

E	n=1,000 O5/C	n=10,000 O5/C
1	100% / 100%	100% / 100%
2	100% / 100%	100% / 100%
3	100% / 100%	100% / 100%
4	100% / 100%	100% / 100%
5	100% / 100%	100% / 100%

That is 80,000 bounded_uniform planning observations, with 80,000 detections from both rules.

By construction,

𝑃
(
𝐶
=
1
∣
𝐵
𝑈
)
≥
𝑃
(
𝑂
5
=
1
∣
𝐵
𝑈
)
.
P(C=1∣BU)≥P(O
5
	​

=1∣BU).

The composite cannot repair an existing O5 trap because it has no veto path.

There is also a historical transcription error. G5D tested trunc_gauss rates above 0.50, using lower Wilson bounds. The proposed G6C tests bounded_uniform rates below 0.50. Both the environment and the direction have changed.

Recommended amendment

If the scientific objective is incremental trap leakage, define

Δ
t
r
a
p
=
𝑃
(
𝐶
=
1
,
𝑂
5
=
0
∣
c
o
n
t
r
o
l
)
.
Δ
trap
	​

=P(C=1,O
5
	​

=0∣control).

Report the absolute trap probabilities of both observers and their incremental difference.

However, bounded_uniform is saturated and therefore largely useless for measuring incremental harm.

The more informative control is trunc_gauss.

Independent frozen-threshold replay on trunc_gauss
Cell	O5	C	Incremental trap rate
E3, n=1,000	64.2375%	72.2875%	+8.0500 pp
E3, n=10,000	66.0750%	86.0750%	+20.0000 pp
E4, n=1,000	87.2625%	87.3250%	+0.0625 pp
E4, n=10,000	89.2625%	95.6625%	+6.4000 pp

This is scientifically important.

At E3|n10000, the composite adds approximately 9.29 pp of torus sensitivity while adding 20 pp of truncated-Gaussian detections.

The added branch is highly responsive to support contraction.

A stricter control-specificity requirement could genuinely falsify the promotion.

I would distinguish two possible objectives before freeze.

Objective	Recommended G6C treatment
Improve detection of departures from an unwrapped Gaussian plane	Report BU and trunc_gauss absolute and incremental rates as mandatory descriptive controls
Improve specificity for a wrapping mechanism	Establish a prespecified incremental trap-leakage ceiling on nonsaturated controls, accepting the substantial predicted failure risk

Do not select the leakage ceiling simply to accommodate the planning observations.

If absolute bounded_uniform rejection below 50% remains a genuine scientific requirement, retain G6C and register the strong expectation that the composite will fail.

A6.2 Equal-α dominance is mathematically unavailable for this construction

This is the strongest conceptual blocker.

The draft claim ceiling describes equal-α statistical dominance.

Write

𝐴
=
{
𝑂
5
=
1
}
A={O
5
	​

=1}

and

𝐵
=
{
𝑂
1
=
1
,
𝑂
2
=
1
,
𝑂
5
=
0
}
.
B={O
1
	​

=1,O
2
	​

=1,O
5
	​

=0}.

The rejection region of C is

𝐴
∪
𝐵
,
𝐴
∩
𝐵
=
∅
.
A∪B,A∩B=∅.

Under the plane null,

𝛼
𝐶
=
𝛼
𝑂
5
+
𝑃
0
(
𝐵
)
.
α
C
	​

=α
O5
	​

+P
0
	​

(B).

Under an alternative,

𝜋
𝐶
=
𝜋
𝑂
5
+
𝑃
1
(
𝐵
)
.
π
C
	​

=π
O5
	​

+P
1
	​

(B).

Now suppose the rules have genuinely identical population α.

Then

𝑃
0
(
𝐵
)
=
0.
P
0
	​

(B)=0.

The unwrapped Gaussian plane has positive density throughout the observation space. The simulated torus, wrapped_matched, bounded_uniform and trunc_gauss continuous observation laws are absolutely continuous with respect to that Gaussian law.

Consequently,

𝑃
0
(
𝐵
)
=
0
  
⟹
  
𝑃
1
(
𝐵
)
=
0.
P
0
	​

(B)=0⟹P
1
	​

(B)=0.

Therefore,

𝛼
𝐶
=
𝛼
𝑂
5
  
⟹
  
𝜋
𝐶
=
𝜋
𝑂
5
α
C
	​

=α
O5
	​

⟹π
C
	​

=π
O5
	​

	​


for these nested rejection regions and continuous distributions.

A strictly nested composite cannot deliver a strict population power gain at literally identical α in this experiment.

The replay empirically exhibits the expected tradeoff.

n	Additional plane FPR	E3 torus sensitivity gain
1,000	+0.4200 pp	+7.8875 pp
10,000	+0.9925 pp	+9.2875 pp

That may still be a very attractive statistical operating point.

It does not establish Pareto dominance when specificity is included.

Recommended claim ceiling

Promotion establishes incremental detection sensitivity of the frozen composite relative to frozen O5 on prespecified simulated alternatives, conditional on independent validation of the composite's plane-null false-positive ceiling. The absolute and incremental false-positive probabilities of both rules are reported. Promotion does not establish equal-size dominance, mechanism specificity, topological identification, or discrimination between observationally equivalent generators.

If equal-size superiority is genuinely the research objective, calibrate the competing rules to a common target, freeze a meaningful size-equivalence tolerance, validate it independently, and repower the comparison allowing discordance in both directions.

That is a different statistical design from the currently proposed nested comparison.

A6.3 G6B risks establishing a mathematical property rather than a useful effect

Under nesting, positive sensitivity increments are guaranteed whenever the additional rejection region has positive probability under the alternative.

The usual McNemar null of marginal equality collapses to

𝑞
=
0.
q=0.

Under that null, even one positive discordance has probability zero in the ideal nested model.

The conventional exact McNemar threshold remains conservative and operationally well-defined. Its conditional fair-discordance interpretation is poorly matched to the structural constraint.

This is another reason to prefer the direct incremental-event binomial test against a nonzero scientific margin.

Also avoid the existing paired_ci() helper for this endpoint. It returns a zero-width interval when both discordance counts are zero.

For a nested gain, an exact binomial interval for 
𝑞
q is simpler and provides sensible uncertainty at the boundary.

A6.4 E-invariant threshold transfer is valid

Verdict for this component — OK.

I verified the frozen threshold values directly in the validated attempt-2 artifact.

Observer	n=1,000	n=10,000
O1	11.852446305701	14.443107410057
O2	0.002087283374	0.000172917678
O5	0.003582201153	0.000353236406

For each observer and n, these values are identical at registered E1, E3, E5 and E10.

The structural argument is sound.

The plane generator ignores E when producing the observed x-column.
O1 depends on maximum absolute displacement.
O2 and O5 search fixed candidate grids.
None receives the true cell period as a decision input.

Therefore, inheritance across E2, E4, E2.5 and E3.25 is justified.

Require a single per-n threshold resolver, which first asserts equality across every historical registered E key. Any disagreement must halt execution.

Do not generate fractional-E planning calibration pools.

A6.5 The O1 saturation cliff is analytically resolvable

The planning report leaves the E3 saturation discrepancy open.

The registered dosage law is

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

For a bounded-domain stream,

2
max
⁡
𝑖
∣
𝑥
𝑖
∣
≤
𝐿
(
𝐸
,
𝑛
)
.
2
i
max
	​

∣x
i
	​

∣≤L(E,n).

O1 becomes deterministic when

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

Thus the exact saturation boundary is

𝐸
∗
=
2
𝑛
[
1
−
Φ
(
𝜏
1
2
𝜎
)
]
.
E
∗
	​

=2n[1−Φ(
2σ
τ
1
	​

	​

)].

Using 
𝜎
=
2
σ=2 and the frozen v5 thresholds gives

n	Deterministic saturation boundary
1,000	3.04546155
10,000	3.05281238

The corresponding torus probabilities, calculated from the periodized Gaussian distribution, are approximately

E	n=1,000	n=10,000
2.50	36.76%	36.40%
3.00	91.37%	90.05%
3.25	100%	100%
4.00	100%	100%

The independent planning replay at E3 gives O1 rates of 91.95% and 90.1875%, respectively.

These agree with the analytical prediction within Monte Carlo variation.

The earlier 100% planning observation at E3 is consistent with the different planning thresholds moving the boundary. The fixed registered observer does not deterministically saturate at E3.

Frontier amendment

Retain E2.5 and E3.25 as exploratory.

Predeclare the analytical boundary and report observed O1 rates against it.

Remove wording implying that the E3 cliff itself remains an unresolved discovery. The deterministic transition is a property of the support inequality.

Do not impose monotonicity on O2, whose discrete candidate-grid behavior can legitimately produce nonmonotonic sensitivity.

A6.6 Multiplicity and six-of-eight interpretation

The eight-way Bonferroni correction is defensible and conservative.

There is no need to replace it solely to obtain more power.

However, six significant comparisons establish a partial-conjunction claim. They do not establish uniform superiority across the complete grid.

The additional two environments are also not independent scientific mechanisms simply because independent seeds were used.

The v6.1 adjudication supports treating torus and wrapped_matched as approximately same-law controls within its registered scope.

Success across both environments provides useful sampler robustness evidence. It supplies little evidence of mechanism discrimination.

Recommended amendments:

Publish all eight primary outcomes and exact intervals.
Keep the full denominator of eight even if two cells are expected to tie.
Require representation across both environments and both n values.
Report the six-of-eight result as partial establishment.
Exclude all frontier rows from primary multiplicity and replacement eligibility.
Do not allow a failed primary to be substituted with a favorable exploratory row.
A6.7 Fidelity and implementation defects

Several implementation details deserve attention before the registered runner is frozen.

A. The decision-rule reference is incomplete

The draft attributes the frozen decisions to v5_common.py.

That file supplies the statistics and paired-test machinery. The actual decision inequalities are implemented in run_v5.py lines 105–109.

Freeze a shared function implementing

Use it across FIT preview, VAL, DOSE and replication.

Store separate valid2 and valid5 flags. A single generic valid field is insufficient to reconstruct all decision paths unambiguously.

B. Warp planning code currently has an uninitialized cursor

In the current warp_cm.py, the updated planning path calculates base but reaches

without initializing cursor within do_plan().

This appears to be a regression following removal of the on-demand threshold pools.

Initialize the cursor from the enumerated ledger before entering the loop.

This does not undermine the completed Battery B artifact, which was generated using the earlier planning path.

C. The fidelity gate is not fully enforced by the current planning path

do_verify() emits a machine-readable verdict and fails on verification failure. The current do_plan() does not itself require a matching PASS artifact.

The v6 runner must independently enforce that precondition.

Require a matching record containing:

Exactly 16,000 verification rows.
Zero decision flips.
Zero validity disagreements.
Fixed numerical tolerance.
Explicit rejection of unexpected NaN and infinite statistics.
Frozen threshold and reference artifact hashes.
Runner and kernel revisions.
Actual host and GPU identity.
Relevant software versions.

A device ordinal such as cuda:0 cannot uniquely identify the verified GPU across hosts.

D. Hash portability

I independently reproduced the documented hashes after accounting for line endings.

Artifact	LF SHA-256 prefix	CRLF SHA-256 prefix
Battery B	6bf1f573	5c571844
Attempt-2 thresholds	ec6a11af	02fc79c4
Validated attempt-2 thresholds	eae9caaa	a66a06fd

The documented hashes correspond to CRLF representations.

This explains a potential Windows/Linux replication failure even when the parsed JSON is identical.

Freeze an explicit hashing convention. Preserve historical raw-byte hashes alongside any new normalized-content hashes.

E. Exact McNemar implementation

The Fraction-based fix is adequate for the proposed comparison.

The explanatory comment still references math.ldexp, although the implementation uses fractions.Fraction.

There is a residual representational edge case when conversion to float underflows before doubling. It has no meaningful effect on the registered significance decision here.

Preserve discordance counts and optionally the exact integer-tail representation or log-p for extreme values.

F. Statistical replication

The proposed X99 and 4070Ti re-derivations establish computational reproducibility.

Require exact agreement of decisions, validity flags, counts and gate verdicts, in addition to the numerical tolerance.

Do not count these re-derivations as independent statistical replication.

A6.8 Existing v6 naming and governance collision

The repository already contains:

PREREG_v6_OVERVIEW.md
PREREG_v6_1.md
A completed G6A null-control adjudication battery.

The new draft reuses G6A–G6D for unrelated decisions.

This creates avoidable ambiguity in the archival record, particularly because the existing overview describes a different G6D union-rule battery and contains a binding pre-dose release checklist.

I recommend a distinct battery identifier, such as v6-COMPOSITE, with gates G6C-A through G6C-D, or a separately numbered registered stage.

Explicitly reconcile the new design with the existing overview, including any superseded requirements.

Recommended amendment package

If this were my registration, I would freeze the following design after amendments.

Component	Recommended specification
Composite	Frozen O5 ∨ (O1 ∧ O2)
Thresholds	Frozen v5 attempt-2, inherited per n
FIT5 preview	Deterministic, diagnostic only
G6A sample	20,000 fresh plane streams per n
G6A decision	Exact one-sided 95% upper bound below 6.5%, both n required
Lower FPR boundary	Descriptive diagnostic
Additional calibration reporting	O5 FPR and exact incremental plane-FPR interval
G6B family	Existing eight primary comparisons
Scientific improvement margin	+1.0 pp
G6B test	Exact one-sided binomial incremental gain, Bonferroni 0.05/8
G6B replication count	1,800 per primary
G6B establishment	≥6/8, with environment-by-n representation
Exact McNemar	Secondary reported statistic
Anti-concordance	Mandatory execution-integrity invariant
Other confirmatory cells	1,100 repetitions
G6C	Absolute and incremental BU/trunc_gauss reporting, with a separate prespecified specificity requirement if scientifically necessary
G6D	E2.5/E3.25 descriptive, 2,200 repetitions
Claim	Increased detection sensitivity within a validated false-positive ceiling
Replication	Independent hardware re-derivation, identical decisions and verdicts
Recommended final ledger

Using the above allocation:

Block	Cells	Reps	Total
VAL6	2	20,000	40,000
Primary DOSE6	8	1,800	14,400
Other confirmatory DOSE6	42	1,100	46,200
Exploratory frontier	20	2,200	44,000
Total new streams			144,600
Namespace	Inclusive range
DOSE6 including frontier	27,400–131,999
CAL6-VAL	1,308,000–1,347,999

These ranges remain subject to the final programmatic registry collision check and atomic reservation.

If you prefer the original significance-only G6B, retain 1,100 across all confirmatory cells and use 27,400–126,399.

Final scientific assessment

The independent replay improves my confidence in the underlying empirical phenomenon.

The composite's mid-dose sensitivity increment survives transfer from noisy planning thresholds to registered frozen thresholds. At E3, it adds approximately 7.75–9.69 percentage points across the four primary torus/WM cells.

That is a substantial and reproducible planning observation.

The more interesting methodological finding is that the additional sensitivity has two measurable costs.

Plane false-positive probability increases by approximately 0.42–0.99 pp.
Truncated-Gaussian detections increase by as much as 20 pp at E3.

The composite appears to exploit additional support-contraction evidence that the refined MLE misses. The current evidence does not establish improved identification of the wrapping mechanism.

That distinction should become the central scientific conclusion the registration is designed to adjudicate.

Final verdict — BLOCKER pending amendments.

I would approve freezing after correction of the seed ledger, historical consumption backfills, G6C redesign, removal of the equal-α dominance claim, separation of Boolean integrity from scientific promotion, and prospective locking of the chosen effect-size and calibration contracts.
