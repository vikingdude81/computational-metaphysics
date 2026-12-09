# Pilot run — EXPLORATORY (not a finding)

Date: 2026-12-08. Engine v0 (selftest 6/6). 5 seeds/cell on the PREREG v1 grid
(registered run will use 20 seeds and a hash-locked entrypoint).

## Observed pattern

- **σ/L ≥ 0.5:** class B recovers both axes at ≤ 0.9% median relative error at every n;
  class C recovers the x-axis identically. Detection fires (detB = 1.0) in all cells.
- **σ/L = 0.25 (boundary regime):** recovery still good (≤ 2.1% at n=100, ≤ 0.1% at
  n ≥ 1000) but the *detection statistic* s fails to cross 0.10 nats/sample once n ≥ 1000
  (wraps too rare for the fold-bump to carry mass). The two statistics separate cleanly:
  MLE pins the period from a handful of fold events, while the threshold test calls it
  undetected. Registered run must report both; neither alone is "the result".
- **Exact scale invariance across L1 ∈ {2,4,8}:** identical numbers at equal σ/L, as
  expected for the wrapped-normal family — useful sanity, confirms no grid artifacts.
- **Class D:** x-error ~0.30–0.38 everywhere (chance), yet s_D ≈ 0.26 (domain shadow,
  documented in PREREG H4b).

## CORRECTION (2026-12-08, adversarial review obj 16)

- The bullet "Cylinders/equivalence pairs: behaved as selftest" was **wrong**: the pilot
  runner emitted only the 36 torus cells above (see JSON `rows`); no cylinder or
  equivalence arm was executed in the pilot. Those claims belong to the selftest only.
  Lesson recorded: result notes must be generated from the artifact JSON, not narrated.
- The n=100 row is demoted to diagnostic-only in PREREG v2 (an H1 condition needs
  n ≥ 1000 for the tolerance to be meaningful).
- Class D numbers above are reinterpreted under v2: v1 "D" = v2 **D1 (scrambled)**;
  the s_D ≈ 0.26 signal is the *radius channel surviving rotation* (domain shadow),
  confirmed by the v2 radius adversary (2.7% rel-err recovery in selftest v2).

## What the pilot changed for the registered run

1. Report recovery AND detection separately in all arms (they disagree at σ/L = 0.25).
2. Keep the n=100 row: it is where H1's ≤5% tolerance actually bites (0.9% worst case so
   far — if it fails at registered seeds, it fails at n=100).
3. No protocol amendments; no thresholds moved. (If they had been, PREREG v2 would exist.)
