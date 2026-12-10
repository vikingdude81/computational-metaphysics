# External review — ChatGPT, v4 + v4.1 chain (2026-12-10)

- Source: https://chatgpt.com/s/t_6b1b2becf7048191b919e2895410fe17 (shared by user)
- Scope reviewed by reviewer: commits 0a8ec4a → 7f253db (13 commits, 28 files),
  preregs, source, trained model coefficients, calibration + per-stream artifacts.
- Reviewer self-declared: read-only; did NOT rerun simulations or verify X99.
- Extracted via Agent Browser CDP (share renders client-side).

## Verification (all claims below cross-checked against our artifacts, 2026-12-10)

| Reviewer claim | Verified? |
|---|---|
| O1 support-detector E3 rates .9175 / .8825 | ✓ recomputed from followup_v4 rows (d_O1 sums) |
| Paired counts O7′ vs O2: E5|n1000 = 144/256/0/0; E3|n10000 = 244/125/1 | ✓ exact match from followup_v41 rows |
| Paired CI O7′−O5: +10.5pp [+5.4,+15.6]; +14.75pp [+9.1,+20.4] | ✓ ours: [+5.20,+15.80], [+8.79,+20.71] (z=2.4977); reviewer's slightly wider/shifted — both exclude 0 |
| max\|x\| largest \|standardized coefficient\| in all 8 O7′ models (6.350 at E3|n10000) | ✓ exact: \|w\| argmax = idx 0 in 8/8 cells; E3|n10000 w0 = −6.350 |
| G4 scorecard table | ✓ matches RESULTS_v4 doc |
| HA established / HB inconclusive / HC pass | ✓ matches dose artifact gates |

## Reviewer's corrections we accept (feed into v5 prereg)

1. **High — paired statistics.** Same-stream observer comparisons must use
   paired CIs / McNemar tests, not independent-proportion Wald intervals.
   Our HB gate used the independent formula; exploratory paired reanalysis
   shows O7′ > O5 at both E3 cells with CIs excluding 0 — real gain, but the
   registered HB gate stays INCONCLUSIVE (superiority ≠ registered equivalence).
2. **High — L/4 feature leak.** O7′ gets an L-dependent feature and is trained
   per cell → not a blind discovery architecture. v5: pooled blind learner.
3. **High — support ≠ identification.** O1 (.9175/.8825) is competitive with
   O7′. Reintroduce truncated + density-matched controls (also v5).
4. **High — include O1 in next fresh confirmatory draw.**
5. **Medium — O5 naming:** "continuous MLE" is really a coarse-to-fine grid MLE.
6. **Medium — O4 seed coupling:** grid shift drawn from same seed namespace as
   the stream; use independent RNG substream.
7. **Medium — G4F bound:** correct level-α power ceiling is min(1, α+TV(P,Q)),
   not TV alone → O6's E1 low power is not necessarily a defect. Accepted;
   our v2 writeups phrased TV as "the cap" — true only as α→0 intuition.
8. **Medium — artifact loading:** pin hashes, validate all strata; boundary-
   aware CIs when both rates are 1.0 (Wald collapses to zero width). Accepted.

## Claims we do NOT adopt

- None rejected as wrong; note the reviewer's paired-CI numbers differ slightly
  from ours (they approximated; ours use the registered z). Direction identical.
- "v3 dosage failure was largely instrument": supported by G4B but G4D is
  'E-sufficiency SUPPORTED for O5 within tested grid' — we keep the
  qualification verbatim, not "restored universally."

## Reviewer's suggested framing (adopted in write-up)

Four limitation layers: ontological / informational / representational /
computational. Strongest supported sentence: "the accessibility of evidence
about an underlying mathematical structure is jointly conditioned by the
structure, the observational interface, and the inference architecture of the
observer."
