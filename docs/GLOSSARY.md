# Glossary

**Form / structure.** A feature of the environment that constrains observations without
being itself an observation. In Experiment 1: the identification (period lattice) of the
channel.

**Manifestation.** The observation stream produced when the environment's covering-space
dynamics is projected through its structure (the wrapped stream).

**Interface.** The fixed observation channel available to an observer class (full 2-D
stream, 1-D projection, scrambled stream). An observer *is* its interface, in these
experiments.

**Observer class.** The v2 taxonomy of interfaces: **A0** covering-space stream
(contains no period information — its own equivalence class), **A1** oracle
(identification received as metadata), **B** indirect full manifestation,
**C** limited projection, **D1** *scrambled* (per-sample rotation; norm-preserving,
hence NOT isolation), **D2** radius-only, **D3** *isolated* (world-invariant local
noise; the environment's structure influences nothing observed). Classes are
architectures, not agents — the "agent" is the fixed estimator attached to each class.

**Observational equivalence — three levels (v2).**
1. **Exact equivalence:** the interfaces induce *identical probability laws*
   (distributional identity, provable analytically — e.g. class C and the y-period).
   Under exact equivalence, evidence updates neither direction (Bayes factor = 1).
2. **Statistical indistinguishability:** a calibrated test (threshold from null
   replicates) fails to reject at the pre-set level. Threshold-relative, not a
   property of the environments.
3. **Practical non-identifiability:** identification is possible in principle but
   the registered estimator/precision cannot extract it (estimator limitation).
Conflating these three was review objection 1; registered reports must name which
level a result demonstrates.

**Six epistemic-limit conditions (v2 taxonomy, from adversarial review).**
Identifiability (uniquely recoverable in a specified model family) / partial
identifiability (some properties recoverable, others not) / observational
equivalence (competing structures induce identical accessible laws) / structural
shadows (invariants survive information-destroying transformations) / model
underdetermination (different generative mechanisms, equivalent observations) /
estimator limitation (information exists, the algorithm fails to extract it).
These separate what reality contains, what the observer can access, and what the
observer can infer — three independent sources of limit, not one phenomenon.

**Alternative-structure control.** The registered arm that constructs environments
observationally equivalent for one class but distinguishable for another (PREREG H3). It
separates *discovery* (inference constrained by the environment) from *fit invention*
(inference underdetermined at the interface).

**Domain shadow.** Effect (selftest v2 + registered H4b'): a scrambled interface
(D1) inherits artifacts of the environment's boundary — rotations of a bounded
domain preserve norms, so a *radius* adversary (`√2·max‖O‖`) recovers the true
period within a few percent with no wrapping mechanism at all. Perfect
interface-blindness is harder to achieve — and harder to *certify* — than
intuition suggests: D1's axis failure is an **estimator limitation**, while only
D3 (world-invariant noise) realizes genuine isolation.

**Recovery / detection.** Recovery = estimating a structure parameter within the
pre-registered tolerance. Detection = passing the pre-registered likelihood-ratio
threshold. Both are machinery terms; neither means "proved true" outside the environment.

**Claim ceiling.** docs/CLAIM_CEILING.md. Every result ships with it.
