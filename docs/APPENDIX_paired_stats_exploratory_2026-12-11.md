# Exploratory paired-statistics appendix (v4 + v4.1 dose artifacts) — 2026-12-11

**Status: EXPLORATORY.** Zero new seeds consumed; read-only re-analysis of the
committed one-shot artifacts. Registered gate verdicts (G4x, HA/HB/HC) are
**unchanged** — this appendix implements the external review's accepted
statistical correction (paired McNemar + paired Δp CIs; see
docs/reviews/chatgpt-review-v4-v41-2026-12-10.md) and pre-exercises the
machinery that PREREG_v5 will use confirmatorily.

- Script: `engine/paired_appendix_exploratory.py`
- Artifact: `results/paired_appendix_exploratory_2026-12-11.json`
  (sha256 `b8fe74ee…3dcf`, O_EXCL; self-check: recomputed marginals match the
  registered rate blocks bit-exactly before any pair was computed)
- Tests: every arm pair × every cell (168 + 24 exact McNemar, two-sided);
  Bonferroni α listed in-artifact (v4 3.72e-4, v4.1 2.60e-3).

## Headline paired results

**v4.1 (hot cells):**
- `E5|n1000`: O5−O2 **+64.00pp** [+56.2, +71.8], p=1.7e-77;
  O7′−O2 **+64.00pp** [same], p=1.7e-77 (identical discordance structure —
  O7′ never loses a detection O5 makes at this cell).
- `E3|n10000`: O7′−O5 **+14.75pp** [+10.1, +19.4], **p=2.7e-10**;
  O5−O2 +16.25pp [+10.3, +22.2], p=1.0e-07.
- The v4.1 **HB gate stays registered as INCONCLUSIVE** (its prereg used
  unpaired Wilson intervals); the paired view shows the HB direction clears
  Bonferroni comfortably — the earlier verdict was a stats-form artifact,
  exactly as the review diagnosed. Promotion requires a fresh preregistered
  paired gate (→ v5).

**v4 (hot cells), paired:**
- `E5|n1000`: O1−O2 +65.25pp; O6−O2 +65.25pp; O7−O2 +65.25pp — at this cell
  the plain support detector O1 and the oracle O6 *tie the best learners*;
  O2 (40-pt grid) is the clear loser, confirming G4B paired.
- `E3|n10000`: O1−O2 **+27.50pp** [+22.4, +32.6] — O1 beats the registered
  grid by paired Bonferroni; O7−O5 +9.50pp [+4.9, +14.1] p=7.7e-05 (v4's
  exploratory O7, pre-v4.1 features); O6−O5 +23.25pp (oracle advantage at E3).

## Reading

Every load-bearing v4/v4.1 direction survives pairing; none reverses sign.
Two claims get **stronger**: (1) instrument-swap effect (G4B) at E5|n1000,
(2) O1 support-detector competitiveness — O1 beats O2 paired at both hot
cells. That is the empirical basis for promoting O1 into the v5 confirmatory
battery and for the v5 contrast "what does the lattice model add over a pure
support cliff test?"
