# Computational Metaphysics: Form, Necessity, and the Limits of Observation

A research program studying **what structures can exist in an environment yet be inaccessible
to a particular observer** — using controlled computational environments, not as proof of any
metaphysical claim, but as *experimental epistemology*: making the assumptions, limits, and
logical structures of metaphysical argument mathematically precise and testable.

Grown out of the Bearer Theory / FourD research program (see
[theology-philosophy-archive](https://github.com/vikingdude81/theology-philosophy-archive),
`topics/computational-metaphysics-program.md`) and a Tractatus 6.422–6.45 reading session,
2026-12-08.

## The core distinction

> **Existence ≠ Observability ≠ Representability ≠ Knowability.**

An observer's inability to represent or detect a structure through a particular interface
does not establish that the structure does not exist. Our experiments *illustrate and
quantify this limitation of observation*; they do **not** and *cannot* establish the
existence of God or any transcendent reality — the hidden structures in our environments are
designed artifacts inside a computational reality. The claim ceiling is stated in every
protocol and is non-negotiable.

What we *can* do scientifically:

1. Show that distinct observer architectures, embedded in the same environment, recover
   provably different fragments of its structure.
2. Construct **observationally equivalent alternative structures** — the control that
   separates "discovered something real" from "invented a fit."
3. Quantify the *interface gap*: when two structures are indistinguishable through one
   interface but distinguishable through another.

## The five framing questions

1. Can an underlying form exist independently of its representation?
2. Can a structure influence a system without being directly represented within it?
3. Can an observer discover an invariant through different manifestations?
4. Is mathematical necessity fundamentally different from physical causation?
5. What determines the limits of what an observer can know?

## Experiment matrix

| Experiment | Research question | Status |
|---|---|---|
| Inaccessible Form (hidden-identification discovery) | Can agents infer a structure they cannot directly observe, and what controls make the inference meaningful? | **pre-registered**, engine v0 live (this repo) |
| Cross-substrate form discovery | Do different architectures independently recover equivalent structures? | prior evidence in FourD (D10c/D11) |
| Hidden geometry inference | Can agents infer unobserved geometry from its effects? | prior evidence: B3 co-rotating-frame transport |
| Mathematical convergence | Do independent systems discover equivalent relations? | planned |
| Temporal vs global observation | How does sequential access differ from whole-trajectory access? | planned (reuses record/gauge material) |
| Constitutive moral development | Can identical behavior arise from fundamentally different internal organizations? | conceptual arm; hypothesis: behavioral equivalence ≠ constitutive equivalence |

## Repository layout

```
docs/
  INACCESSIBLE_FORM_PREREG.md   # pre-registration for experiment 1 (commit-locked before runs)
  CLAIM_CEILING.md              # what no result in this program can establish
  GLOSSARY.md                   # form / manifestation / interface / observer class
engine/
  env.py         # hidden-identification environments (torus / Klein / cylinder / no-structure)
  observers.py   # observer classes A-D + lattice estimator (periodized Gaussian MLE)
  run_selftest.py# ENGINE VALIDATION ONLY — never counts as an experimental result
  run_pilot.py   # exploratory pilot (labeled), pre-dates any registered run
```

## Method discipline (inherited from FourD)

- Pre-registration before first registered run: hypotheses, arms, metrics, controls, and
  stopping rules committed **before** data exists. Events are two-sided; effects near zero
  are reported, not extrapolated.
- **Null controls are load-bearing:** no-structure environment, randomized structures, and
  — the hard one — *observationally equivalent alternative structures*.
- Engine selftests validate the machinery (controls behave as designed); they are labeled
  and never reported as findings.

## Reviewers

External review (including by LLMs) is explicitly welcomed. Start with
`docs/INACCESSIBLE_FORM_PREREG.md` — the sharpest criticisms should target the
alternative-structure control design and the claim ceiling.

## License

MIT
