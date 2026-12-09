# Pre-Registration — Experiment 1: The Inaccessible Form (Hidden-Identification Discovery)

Status: **PRE-REGISTERED** (this file is committed before any registered run; runs executed
before this file is committed are labeled EXPLORATORY and cannot be reported as findings).
Date: 2026-12-08. Author: Alex Bone (program), engine v0 by Hermes. Script hash of the
registered run entrypoint will be appended to this file before the registered run executes.

## 1. Environment family

A 2-D Euclidean covering plane with displacement observations `d ~ N(0, σ²I₂)` i.i.d.
(n samples), projected through an **identification channel**:

- **torus(L1, L2)** — both axes wrapped to `[−L/2, L/2)` (hidden lattice structure);
- **cylinder(L1)** — only the x-axis wrapped;
- **plane** — no identification (no-structure control).

The structure (the identification) *influences every observation* (it bounds and folds them)
but is *never itself an observation*.

## 2. Observer classes

- **A (direct):** observes the covering-space stream (oracle ceiling; defines what "the
  structure" is operationally).
- **B (indirect, full):** observes the full 2-D manifestation stream through the channel.
- **C (limited projection):** observes only the x-coordinate stream.
- **D (isolated):** observes the stream with per-sample random rotation (scrambles access to
  coordinate-aligned structure).

## 3. Estimator (fixed in advance)

For each candidate period `L` on a fixed log grid `G` (40 points, `L ∈ [1, 32]`), the
1-D **periodized-Gaussian** log-likelihood of stream `x`:

`ll(L) = Σᵢ log Σ_{|m|≤K} N(xᵢ − m·L ; σ)`,  `K = ⌈4σ/L⌉+1`

with the **fundamental domain in the model**: the candidate density is the periodized
Gaussian restricted to `[−L/2, L/2)`; any candidate whose domain excludes an observed point
has likelihood 0. (Without the domain term the likelihood is non-parsimonious — dense
lattices then fit *any* data at least as well, which is precisely the "invented fit" failure
mode this program exists to control. Domain inclusion is the correct normalization of the
stated likelihood, not an amendment.) σ is **known** to the estimator in v0 (deliberate
simplification; σ-estimation is a v1 amendment and must not be added after seeing
registered data). Estimation is two-stage: argmax over `G`, then local refinement over
±1 grid step (200 linear steps) so the 5% recovery tolerance is achievable at the ~9%
coarse log-grid spacing. Class B scores a lattice as `ll(L1) + ll(L2)`; class C only
`ll(L1)`.

Derived statistics (fixed):
- **recovery error:** `|L̂ − L| / L` for each axis that the observer can access;
- **structure signal:** `s = [ll(L̂_small) − ll(L_max)] / n` (nats/sample), where
  `L̂_small` maximizes ll over `G ∩ [1, 16]` and `L_max = 32` is the no-structure reference;
- **detection rule:** "structure detected" iff `s ≥ 0.10` nats/sample.

## 4. Hypotheses (two-sided; all arms reported regardless of outcome)

- **H1 (inference):** For torus environments with `σ ≥ 0.5·L`, class B achieves recovery
  error ≤ 5% on both axes for n ≥ 1000.
- **H2 (interface limitation):** Class C recovers the x-period at the same tolerance, but is
  informationally blind to the y-period: no monotone relation between C's y-axis argmax and
  the true L2 across seeds.
- **H3 (alternative-structure equivalence):** For two environments `torus(L1, L2a)` and
  `torus(L1, L2b)`, `L2a ≠ L2b`: class C's x-streams are statistically indistinguishable
  (two-sample KS test fails to reject at α=0.05 in ≥ 80% of seed pairs), while class B
  separates them (per-sample ll difference on the y-stream ≥ 0.10 nats for n ≥ 1000).
  This is the control that separates *discovery* from *fit invention*: what C cannot
  distinguish, C is not entitled to claim — and what B can distinguish through a different
  interface is *real relative to the environment* without being an observation.
- **H4 (chance controls):**
  - H4a: class B on **plane** environments: false-positive detection ≤ 5% of seeds.
  - H4b: class D on structured environments: x-axis **recovery error** ≥ 20% (median),
    i.e. no period recovery. Note (from engine selftest, pre-registration-time
    observation): D's detection statistic `s` does NOT fall to the plane baseline, because
    per-sample random rotation preserves the *boundedness* of the domain (rotated square
    support ⇒ annular marginal with bumps at the domain radius). A fully isolated interface
    still inherits a shadow of the environment's boundary — recorded as a substantive
    interface-theory observation, not a detection of the lattice. `s` is therefore reported
    for D but not used as its success/failure statistic.
  - H4c (**randomized structures**): for L1, L2 drawn uniformly from the grid, recovery
    performance must match the fixed-L case (no accidental memorization of the grid).

## 5. Grid, arms, seeds

`L1 ∈ {2, 4, 8}` × `σ/L1 ∈ {0.25, 0.5, 1.0, 2.0}` × `n ∈ {100, 1_000, 10_000}`,
**20 seeds per cell** (registered), arms: torus (B, C, D), cylinder (B, C), plane (B, D),
equivalence pairs (L2a=3, L2b=7 at each L1) for classes B and C.
Statistics: trimmed means (10%) and medians of recovery error and s; per-seed event counts
(pass/fail per hypothesis), never n-extrapolation from near-zero effects.

## 6. Stopping rules and reporting

- Single registered run per protocol version; results published in full including any
  arms that fail to support H1–H3 (events are two-sided).
- If any chance control (H4) fails, all positive results in the same run are **downgraded
  to suggestive** and the protocol is amended before any confirmatory run.
- Amendments to σ-known, grid, or threshold are versioned (`PREREG_v2…`) and the registered
  run of the old version is reported as-is.

## 7. Claim ceiling (verbatim, non-negotiable)

These experiments demonstrate the *validity and limits of reasoning about inaccessible
structures inside a designed computational reality*. The hidden identification is an
artifact of the environment's design. **No result in this program can establish the
existence of God or a transcendent reality**, and none will be reported as if it could.
What is transferred to the philosophical discussion is a precision result: distinct
observer architectures provably recover provably different fragments of one environment's
structure, and *observational equivalence is the correct formalization of "cannot know
through this interface"* — not "does not exist."
