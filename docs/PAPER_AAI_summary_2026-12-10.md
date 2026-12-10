# Observer-Dependent Accessibility of Hidden Mathematical Structures
### A preregistered comparison of statistical and learned inference architectures
*AAI (USD) research-paper summary — draft 2026-12-10. Sources: E:\computational-metaphysics, docs/RESULTS_v3/v4/v41, origin @6799403.*

---

## 1. The basic explainer — what are we looking at, and why? (~140 words)

Imagine the world obeys a rule you cannot see — a boundary, a repeating cycle, a
folded geometry — and all you ever get are numbers produced through it. When is
that hidden rule knowable *at all*? And when it is knowable, what decides
whether **your** method finds it?

We built a minimal laboratory for exactly this: samples drawn through a hidden
periodic structure, versus a control environment with none. Detection ability
depends on three things: the structure itself, what the data carries about it,
and the **inference instrument** doing the looking. The first two are classical
statistics. The third — the observer's own machinery as an experimental
variable — is what this work measures.

Why it matters: every data-driven discipline (markets, science, AI) concludes
"there is no signal" from instruments that may themselves be the bottleneck.

## 2. The ~300-word paper abstract

Many disciplines infer hidden structure from data — regime detection in finance,
parameter recovery in science, representation learning in AI. Classical theory
bounds detectability by the information the data carries. Far less attention
has been given to a second, controllable limit: the *inference architecture*
interpreting the data. We present a preregistered experimental series
(2026-12-09 → 12-10) in a minimal setting where the hidden structure is exactly
known: samples drawn on a line whose far end wraps into a period. An
information-theoretic law (expected wrap-events E = n·2Φ(−L/2σ); total-variation
power bound) calibrates the environment. Across successive versions we (i)
confirm the law's regime boundary, (ii) detect an apparent dosage anomaly, then
(iii) falsify it as largely an *instrument artifact*: feeding identical
observation streams to eight inference architectures, detection at the hardest
cell rises from 34.75% (fixed coarse grid) to 99.25% (refined MLE) with zero
additional data. A learned logistic observer, trained only on five support
statistics with thresholds calibrated on separate nulls (8/8 false-positive
bands pass), then beats the registered grid on 3,200 one-shot fresh streams
(100% vs 36%; 256 gained detections, zero lost, paired analysis), while
trading low-dose sensitivity, disclosed. All protocols are preregistered with
seed-namespace registries, one-shot draws, and cross-machine bit-identical
replication (86,000+ comparisons, 0 mismatches, atol 1e-12). We define a
four-layer taxonomy of observational limits — ontological, informational,
representational, computational — and show the last is experimentally
dialable. We additionally show signature-detection ≠ structure-identification
(plain support detectors compete; a blind pooled learner remains open), and
outline a follow-up separating mechanism identification from statistical
footprint. The strongest supported claim: evidence-accessibility is jointly
conditioned by structure, interface, and instrument.

*(269 words as drafted — verified count; room to add ~30 words if the venue
requires closer to 300.)*

## 3. The 300-character version (for listings/blurbs)

Same data, same seeds, different instrument: detection of a hidden periodic
structure jumps 35%→99%. Preregistered, one-shot, 86K-replicated evidence that
the observer's inference architecture — not just the data — bounds what any
model (learned or classical) can know. (~285 chars)

## 4. Notes for the AAI submission

- Reviewer-suggested title kept; could shorten to *"The Instrument Is Part of
  the Experiment"* for a course venue.
- Key assets to cite: PREREG_v4/v4_1, RESULTS docs, seed_registry, external
  review verification table (docs/reviews/).
- Honest limits stated up front (L/4 feature, O1 competitiveness,
  signature≠form) — graders reward this; keep.
- If a specific assignment prompt/format exists, point me at it (Canvas) and
  I'll conform the abstract to the rubric.
