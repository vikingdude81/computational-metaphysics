# PREREG v6.1 — G6A null-control adjudication battery (registered 2026-12-12)

Status: REGISTERED with AMENDMENT 1 (2026-12-12, pre-reservation), not
yet executed (engine implementation pending). Amendment 1 implements the
ChatGPT pre-execution adversarial review (docs/reviews/
chatgpt-review-v61-preexec-2026-12-12.md) — every defect accepted only
after independent verification against the code, the registry, and
recomputation.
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

## Prior diagnostic (v6.0, already run, no gates) — CORRECTED by Amendment 1

results/density_match_audit_v6.json (recomputed 2026-12-12 with corrected
tensorization; --recompute mode, same frozen DIAG seeds): H²₁=3.363e-8
(E3|n10000, 4001-grid). The originally reported "≈1.83pp cloud bound"
was the JOINT HELLINGER DISTANCE H_n, not a TV upper bound. Correct
bound: TV_n ≤ √(1−(1−H₁²)^(2n)) ⇒
- E3|n10000: TV_cloud ≤ 2.59pp (4001) / 0.65pp (16001) / 0.16pp (64001)
- E5|n1000:  TV_cloud ≤ 0.60pp (4001) / 0.15pp (16001) / 0.04pp (64001)
O(step²) ladder convergence; KS non-rejection at 250k draws (corrected
α=0.01 two-sample coefficient 1.628; max KS 0.00320 < crit 0.00460).
These bound POPULATION law differences; they do not quantify what
fraction of any particular observed sample offset is causal. The
v6.0-era phrase "numerical bias accounts for at most ~one-third of the
offset" is WITHDRAWN (see dated correction in RESULTS_v5 ERRATUM).

## Arms and controls

Primary cells: E3|n10000, E5|n1000 (the two G5C hot cells).
Observers: O5, O7′ (the two violating arms) + O1 (indifferent in v5;
positive control that the pipeline is alive).

REPS = 12000 clouds per (arm, cell). Frozen 2026-12-12 by prospective
power analysis (Monte-Carlo, planning rates from v5 dose JSON hot cells
p≈0.78–0.89, true difference 0, independent-proportion score CIs,
z=3.227, margin ±3pp): per-test equivalence power ≥0.99 at p=0.8–0.9;
joint 8-comparison family power ≥0.93 at p=0.8. If observed rates land
in the intermediate range (p≈0.5–0.65), registered gates may honestly
return INCONCLUSIVE — a permitted outcome, never grounds for post-hoc
N inflation.

Arms (all B-class x-column streams, SIGMA=2.0, L_of as v5):
- A1 torus (reference; legacy v5 generator path preserved exactly)
- A2 torus, independent second draw (C2 same-law control)
- A3 WM grid 4001 (as v5; legacy v5 generator path preserved exactly)
- A4 WM grid 64001 (C4 ladder rung)
- A5 WM-HIPREC: INDEPENDENTLY IMPLEMENTED rejection sampler
  (Amendment 1; supersedes the adaptive-quadrature + Brent inverse-CDF
  design, which cannot certify induced-law TV from quadrature/root
  tolerances alone): propose X ~ U[−L/2, L/2), U ~ U[0,1]; accept iff
  U ≤ f̂_L(X)/M, where f̂_L is the periodized Gaussian density
  f_L(x) = Σ_k φ((x+kL)/σ)/L evaluated with analytically bounded
  Gaussian-image truncation (omitted-image mass bounded via stable
  Mills-ratio tail bounds; truncation index set chosen so residual
  mass ≤ 1e-10), and M is a proven upper bound on f_L (M = f_L(0),
  log-concavity of the periodized Gaussian on [−L/2, L/2), asserted
  in code with a certified numeric check).
  Induced-law error certificate: ½∫|f̂_L − f_L| dx ≤ ε₁ with
  REGISTERED BUDGET ε₁ ≤ 1e-8 per sample ⇒ TV_cloud ≤ n·ε₁ ≤ 1e-4
  ≪ the 3pp margin. The certificate applies to IDEAL continuous laws;
  the machine-level statement is made on a common finite-precision
  observation space (float64): A1 and A5 coordinates pass through the
  identical double-precision observation channel and the certificate
  reports bin-wise probability differences on that channel. A
  same-law claim about ideal samplers is NOT claimed as bit-level
  same-law for the implementations.

Controls without dose draws:
- C1 exact identity: feed A1's arrays under the WM label; scores and
  decisions must be BIT-identical to A1 (and to A3 when arrays equal).
  Any difference ⇒ implementation broken or out-of-interface info.
- C3 label permutation: permute environment labels over pooled
  (A1∪A3) clouds; permutation test of detector-label association,
  B=10,000 permutations. (Amendment 1:) permutation driven by an
  explicit Generator(PCG64(SeedSequence([namespace, 91]))) substream;
  labels permuted JOINTLY across observers to preserve their
  dependence structure; diagnostic p reported (no gate); interpreted
  as exchangeability evidence only, never causal identification.
- C6 tail audit: per (arm,cell): support endpoints, max|x|, top-10
  order statistics, tail counts at 0.49L/0.45L. (Amendment 1:) the
  registered statistic set is FIXED at 4 statistics × 5 arms × 2
  cells = 40; per-statistic consistency band is a two-sided exact
  binomial band at 1 − 0.01/40 (Bonferroni over 40) against analytic
  periodized-Gaussian tail probabilities with truncation error added
  to the band endpoints; PASS iff all 40 fall in band.
- C7 calibration replay: rerun the v5 tau calibration decision path
  through the SHARED score-and-decision function used by dose;
  threshold semantics must be identical (bitwise on scores).
  (Amendment 1:) C7-frozen establishes computational consistency only,
  NOT null false-positive control. Therefore also registered:
  - C7-fresh-null: fresh null draws at both hot cells (namespaces
    below); observed O5/O7′/O1 null FP rates must fall inside Wilson
    99% bands around the calibration target 0.05.
  - C7-positivity: O1 positive control on a fresh torus E3|n10000
    draw — observed detection rate must exceed 0.50 (detector
    sensitivity demonstrated on a genuine positive).

## Gates (all pre-registered)

(Amendment 1:) PRIMARY FAMILY = 8 simultaneous two-sided intervals:
G6A.2 (4) + G6A.4 (4). Bonferroni critical value
z = Φ⁻¹(1 − α/(2m)) = 3.227 (m=8, family-wise α=0.01, two-sided
simultaneous coverage; corrects the previously written z=2.638 and the
miscount of the comparison family). Guarantee registered: simultaneous
confidence coverage of the 8 primary comparisons (not an
intersection-union claim). Secondary contrasts (A1−A3, A1−A4, A3−A5)
are DESCRIPTIVE DIAGNOSTICS with unadjusted CIs and carry no
inferential claim unless a later dated amendment allocates them error
budget.

(Amendment 1:) Environment arms use independent seed blocks ⇒ all
primary contrasts use INDEPENDENT-PROPORTION score CIs (Newcombe
hybrid Wilson). Paired methods are used ONLY for legitimately paired
comparisons (C1 identical-cloud bit checks). A coupled common-uniforms
A3−A5 mechanism study would need its own registered sampling design.

Three-outcome adjudication for every equivalence contrast (Amendment 1
— failure to establish equivalence ≠ establishment of separation):
- CI entirely inside ±0.03 ⇒ EQUIVALENCE ESTABLISHED
- CI entirely beyond one margin ⇒ SEPARATION ESTABLISHED
- otherwise ⇒ INCONCLUSIVE

Gates:
- G6A.1 (identity): C1 bit-identity. PASS iff exact.
- G6A.2 (same-law): O5, O7′ Δp(A1−A2) per hot cell (4 of 8 primary)
  ⇒ EQUIVALENCE ESTABLISHED required.
- G6A.3 (grid refinement): Δp(A1−A4) CIs ⊂ ±0.03 (descriptive; 2
  secondary comparisons). The registered ladder requirement is the
  ANALYTIC error-bound ladder (v6.0 audit: H²₁ and TV bounds decrease
  at O(step²) with grid resolution) — a design requirement, already
  demonstrated. Observed-rate monotonicity |Δ(A4)| < |Δ(A3)| is
  DESCRIPTIVE only, never a gate (finite-sample detector rates need
  not converge monotonically).
- G6A.4 (hiprec decisive): Δp(A1−A5) for O5 and O7′ at both cells
  (4 of 8 primary) ⇒ EQUIVALENCE ESTABLISHED required.
- G6A.5 (tails): C6 all-40-statistic band consistency.
- G6A.6 (calibration): C7-frozen bitwise identity AND C7-fresh-null
  Wilson bands AND C7-positivity > 0.50.
- G6A.7 (multiplicity sanity): report P(≥1 nominal violation in 40
  v5-G5C comparisons | exact nulls) ≈ 1−0.95⁴⁰ = 87.1% under the
  independence illustration as a limits-of-inference paragraph; no
  retroactive change to any v5 verdict.

Adjudication map (registered):
- G6A.2 + G6A.4 EQUIVALENCE ESTABLISHED ⇒ numerical-artifact +
  fluctuation reading SUPPORTED for the G5C violation; the
  form-sensing reading gets NO support from v5. Per the claim ceiling
  this does NOT establish that approximation CAUSED the v5 offset.
- G6A.4 SEPARATION ESTABLISHED (CI beyond margin) ⇒ leakage /
  out-of-interface mechanism NOT excluded; before any mechanism claim,
  v6.2's strict-I0 equivalence construction is the next registered
  step.
- G6A.4 INCONCLUSIVE ⇒ no mechanism verdict from this battery; a
  higher-REPS rerun requires a dated amendment + fresh namespaces.
- Any FAIL of G6A.1/G6A.6 ⇒ engine defect: halt, fix, re-run v6.1 in
  fresh namespaces; no v6.2 until clean.

## Reproducibility tiers (Amendment 1)

Replication must separately report:
- R0 random-input identity: per-cloud SHA-256 over canonical
  little-endian float64 bytes (shape header + C-order bytes) of raw
  generated arrays.
- R1 numerical identity: bitwise comparison of scores, features,
  fitted parameters (NaN/Inf compared as bit patterns; a tolerance
  mode additionally reports abs/rel/ULP differences and MUST NOT let
  NaN comparisons escape mismatch detection).
- R2 decision identity: per-cloud decision equality for every observer.
- R3 inferential identity: rates, CIs, gate verdicts.
Same-seed replication = computational reproducibility only; fresh-seed
confirmation is a separate statistical result and is what the
namespace discipline buys.

Engine requirements: explicit Generator(PCG64(SeedSequence([namespace,
component]))) with registered distinct component ids (uniforms,
proposals, acceptance tests, permutations) for all NEW v6 streams; A1
and A3 keep the legacy v5 calling convention verbatim (changing the
stream would change the draws even under the same nominal law).
Thread env (OMP_NUM_THREADS=1, OPENBLAS_NUM_THREADS=1,
MKL_NUM_THREADS=1, BLIS_NUM_THREADS=1, NUMEXPR_NUM_THREADS=1,
PYTHONHASHSEED=0, CUDA_VISIBLE_DEVICES="") exported before numpy/
scipy import; v6.1 is CPU-only on all hosts (GPU lanes separate).
Manifest records: git commit + clean-tree status; python/numpy/scipy
versions and file hashes; BLAS vendor and build config; CPU model and
SIMD feature set; RNG component map; exact binary values (hex float)
of L, sigma, grids, thresholds; sampler certificate hashes; per-cloud
input hashes; outputs (scores, decisions, CIs, gate results).
Replication harness exits NONZERO on registered failure. Record
decision-boundary margins m(X) = s(X) − τ per cloud (direction
reversed for O1's ≤-rule) so 1e-12-scale score differences are
assessed against actual decision margins.

## Claim ceiling (Amendment 1)

Disappearance of the v5 offset under corrected sampling supports
observational equivalence at the registered experimental resolution;
it does NOT establish that numerical approximation caused the original
discrepancy. No form-sensing, topology-sensing, or violation of the
mathematical TV ceiling may be inferred from failure to establish
equivalence.

## Seed namespaces (Amendment 1 — corrected ledger, atomic reservation)

Registry series "v6.1-diag": 3010000–3149999. Reservation is ATOMIC:
all ranges below are written to the registry (status reserved) BEFORE
any RNG initialization or sample generation; status flips to consumed
at launch. A crash after reservation still consumes them. (Amendment 1
correction: five arms × two cells = TEN 12,000-seed blocks, not eight
× 4,000.)

- A1  E3|n10000: 3010000–3021999   A1  E5|n1000: 3022000–3033999
- A2  E3|n10000: 3034000–3045999   A2  E5|n1000: 3046000–3057999
- A3  E3|n10000: 3058000–3069999   A3  E5|n1000: 3070000–3081999
- A4  E3|n10000: 3082000–3093999   A4  E5|n1000: 3094000–3105999
- A5  E3|n10000: 3106000–3117999   A5  E5|n1000: 3118000–3129999

- C7-fresh-null E3|n10000: 3130000–3134999
- C7-fresh-null E5|n1000:  3135000–3139999
- C7-positivity (torus E3|n10000): 3140000–3144999
- Development dry-run (end-to-end, no gates, 500 clouds/arm/cell,
  must pass on both hosts before any gated namespace is touched):
  3145000–3149999.
Permutation control (C3) relabels dose draws plus its registered
permutation component (no new seeds). Collision audit vs full registry
executed at reservation (CHECKLIST item 11).

## Execution split (registered)

Dose split across fleet hosts BY ARM (keeps per-arm streams
contiguous): X99 (192.168.50.167) runs A1, A2, A3; 4070Ti
(192.168.50.3) runs A4, A5 + C7 controls. Dry run must pass end-to-end
on both hosts before any gated namespace is touched.

## Halt rules

- Any gate infrastructure error (import, hash, registry) ⇒ halt before
  first draw; reserved namespaces are nevertheless consumed if any
  generation call has begun.
- G6A.1 or G6A.6 failure mid-run ⇒ full disclosure, namespace consumed.
- No new observer, margin, cell, statistic or CI method may be added
  post-draw.

## AMENDMENT 2 (dated 2026-12-12) — A4 namespace void, re-reserved

Forensics: the first detached launch of arm A4 on the 4070Ti box
(192.168.50.3) died silently at startup (console teardown during ssh
detach). The process had already marked its reserved blocks
3082000-3093999 and 3094000-3105999 consumed in the box-local registry
copy; no arm JSON artifact and no R0 stream hashes were produced.
Under the one-shot rule those blocks are VOID: they are recorded
consumed in the canonical hub registry and their seed space is
considered spent (a partial-startup may have begun draws).

Remedy: arm A4 (arm spec, scorer, dry-gate artifacts all unchanged;
dry-gate passed on this box for A4 pre- and post-amendment with
identical rates) is re-run on freshly reserved contiguous blocks
3150000-3161999 (E3|n10000) and 3162000-3173999 (E5|n1000). No new
observer, margin, cell, statistic, or CI method is introduced; only
the seed namespace moves. This is a dated amendment per the registry
protocol, disclosed in the run report.

---

## AMENDMENT 3 — 2026-12-12 (Windows filename defect; A4 deterministic re-derivation)

**Forensics.** The 4070Ti production run of A4 (fresh blocks 3150000–3161999,
3162000–3173999 per AMENDMENT 2) completed the FULL computation of the
E3|n10000 block and then crashed at artifact save: the decisions-npz path
embeds the cell key `E3|n10000`, and `|` is an illegal filename character on
Windows (OSError Errno 22). The E5|n1000 block was never drawn. No output
artifact was produced; no decisions were ever observed by any agent.

**Remedy (no statistical content changes).** (1) The harness now sanitizes
artifact filenames (`|` -> `_` on save; finalize reads either variant). This
touches no RNG stream, no draw order, no statistic. (2) A4 is RE-DERIVED on
the SAME namespaces 3150000–3161999 / 3162000–3173999 via the new
`--rederive` flag. Rationale: the block's output is a deterministic pure
function of (arm spec, cell, recorded seed block, code hash). No outcomes
from these seeds were ever observed, so re-derivation creates no
selection/peeking opportunity — cherry-picking is logically excluded, unlike
AMENDMENT 2 where the orphan startup state made identity unverifiable. The
seed numbers themselves do not move. (3) A5 and C7 namespaces are untouched
(status reserved) and run normally. No new observer, margin, cell,
statistic, or CI method; only the artifact filename and the explicit
recording that A4's two blocks were consumed by the crashed derivation and
are re-derived bit-identically.

---

## AMENDMENT 4 — 2026-12-12 (C6 maxabs band numeric defect; C7null re-derivation)

**Forensics.** `--c7` on the hub crashed in `run_block` for C7null E3|n10000
with `OverflowError` computing the C6 maxabs band. Two stacked defects,
both confined to the band CALCULATION (post-draw code — no draw, scorer, or
decision path touched):
1. `c6_tail_q("C7null")` used a Mills-UPPER asymptotic series, which is
   invalid for t/sigma < ~3: at the bracket end 0.05*Lc it returns a huge
   value, making `(1-qt)**(n*n_clouds)` a negative-base power with exponent
   up to 1.2e8 (errno 34).
2. Even sign-safe, the bracket ceiling 0.5*Lc is torus-specific (wrapped
   support bound); the plane null's band root lies near t/sigma ~ 6, beyond
   it — brentq would have raised next.
The C7null E3|n10000 block drew its full reserved namespace (3130000–3134999)
then produced no artifact; no decisions were ever observed.

**Remedy.** (1) C7null tail = exact 2*Phi(-t/sigma) (scipy norm.sf);
(2) block prefix probability evaluated in log space
(exp(N*log1p(-q))) — mathematically identical, cannot overflow;
(3) C7null bracket ceiling 8*sigma; torus-arm bands unchanged (verified
identical roots pre-run). (4) C7null E3|n10000 is RE-DERIVED on the same
namespace via `--c7 --rederive` (deterministic pure function of recorded
seeds; nothing observed — same rationale as AMENDMENT 3). C7null E5|n1000
and C7pos E3|n10000 never started and run normally from their reserved
blocks. No new observer, margin, cell, statistic, or CI method. Note: the
v6.1 dry-gate covered arms A1–A5 only; future batteries must dry-gate the
C7 path too (recorded as a process lesson, not a protocol change).
