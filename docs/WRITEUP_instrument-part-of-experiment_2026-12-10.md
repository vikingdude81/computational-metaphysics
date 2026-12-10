# The Instrument Is Part of the Experiment
### A short write-up on what the computational-metaphysics line has actually shown (v1 → v4.1)

*Draft 2026-12-10, seed ~400–4,599 line, E:\computational-metaphysics. Companion: docs/RESULTS_v3/v4/v41, external review docs/reviews/chatgpt-review-v4-v41-2026-12-10.md.*

## The question

Suppose the world obeys a mathematical structure you cannot see — a boundary, a
periodicity, a folded geometry — and all you get is a stream of numbers produced
through it. When is that hidden form *knowable at all*, and when it is knowable,
what decides whether **your** instrument finds it?

We built a minimal laboratory for this. Observations are drawn from a line of
length L whose far end wraps back to the start (a circle), with Gaussian noise;
the control environment is the same line without wrap. Nothing about the task is
metaphysical — but everything about the answer is about observers.

## The ladder

**v1–v2 — the wall exists.** Detection power obeys a closed law: expected wrap
events E = n·2Φ(−L/2σ), and total variation TV = 1−e^(−E) bounds how well *any*
observer can do. Short line, many samples → visible. Long line, rare wraps →
genuinely invisible. This is an information limit, not an engineering limit.

**v3 — the wall moved when we looked closer, and we blamed the wrong thing.**
A matched-dosage test seemed to show that doubling the sample size changed
detectability *beyond* what the law predicts. We preregistered that as a real
effect; it survived one-shot testing. It was also, as an external review caught
and we verified, partly an artifact of our own detection pipeline. Corrected,
the dosage law mostly stands. Falsification inside our own protocol, on record.

**v4 — the decisive experiment.** Same streams. Same seeds. Same data. We fed
identical observation sequences to eight different *inference architectures*.
At the two hardest cells:

| cell | coarse grid (O2) | refined MLE (O5) |
|---|---|---|
| E=5, n=1,000 | 34.75% | **99.25%** |
| E=3, n=10,000 | 60.75% | 77.5% |

Nothing about the world changed between those columns. The *instrument*
changed. A lattice-grid fit on 40 points silently falls into resonance with the
hidden period and loses two thirds of its power; a finer estimator recovers
almost all of it. The apparent failure of the dosage law in v3 was largely this:
the mathematical relationship was more stable than the instrument measuring it.

**v4.1 — a trained model beats the textbook, on fresh data.** We fit a logistic
observer on five plain support features (max|x|, mean x², three tail fractions),
calibrated its threshold on separate nulls (8/8 false-positive bands pass), then
drew 3,200 never-used streams in one shot:

- E5|n1000: learned **100%** vs grid **36%** — 256 streams detected by the
  learner that the grid missed, with **zero** detections lost (paired counts
  verified by independent reanalysis: 144/256/0/0).
- E3|n10000: learned **92.25%** vs grid **61.25%**, and above the refined MLE
  (+14.75 pp, paired CI excludes zero).
- Cost disclosed: at the lowest dose (E1) the learner is slightly *worse* than
  the registered arms. It buys mid-range power with low-end sensitivity.

X99 re-ran every comparison bit-identically (25,600 checks, 0 mismatches,
1e-12 tolerance, different numpy/python). The whole chain is preregistered,
one-shot, namespace-registered, and push-verified (`7f253db`).

## What we can claim, and what we can't

**Claimed:** detection of a hidden mathematical structure is jointly determined
by (a) the structure, (b) what the observations carry about it, and (c) the
inference architecture reading them. We have isolated component (c)
experimentally: 34.75% → 99.25% with zero new information.

**Not claimed:** that any observer here *discovers the form*. A paired
support-only detector (O1) scored 91.75%/88.25% at the same E3 cells —
competitive with everything. What the learners have learned is the *statistical
signature* a form leaves, not the form itself. And our learner sees an
L/4 feature, which a blind investigator would not have.

The honest taxonomy, now backed by data:

1. **Ontological** — does the structure exist? (fixed by the environment)
2. **Informational** — do observations carry it? (TV = 1−e^(−E); v2 law)
3. **Representational** — can the observer encode it? (class A–D ladder, v2)
4. **Computational** — does its inference procedure extract it? (v4: the grid
   resonance; v4.1: learned vs analytic)

Two of those four limits are about the *knower*, not the known, and both are
now experimental variables you can dial up and down on demand.

## Why it matters beyond the toy

The lesson generalizes to anything that infers structure from data — including
markets, our actual domain. A regime that is "invisible" at one resolution may
be an artifact of the estimator's lattice, not of the data: the same question
we ask of GEX wall detection at daily-bar aliasing shows up here as grid
resonance at 40 points. Before concluding "the signal isn't there," one must
first ask what instrument-class was used, and whether its answer survives an
estimator swap. And before trusting a learned model: check the paired
discordant counts, run fresh-seed one-shots, and verify it didn't peek at the
answer (L/4).

## Next (v5, sketched, not yet preregistered)

Move from detection to *identification*: add truncated-Gaussian and
density-matched controls so that "leaves a signature" and "reveals the
mechanism" are separable; run a **blind** pooled learner with no L-dependent
features and test generalization to unseen periods and geometries; use paired
statistics (McNemar) throughout. If a blind learner can go from signature to
structure — and say when two structures are observationally indistinguishable —
that is a genuine epistemological boundary, measured rather than argued.
