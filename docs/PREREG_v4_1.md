# PREREG v4.1 — Support-Feature Learned Observer (O7′) Confirmatory Draw (2026-12-10)

## Selection disclosure (fixed before this file is committed)
Arms and features were chosen from the EXPLORATORY reanalysis
`results/followup_v4_exploratory_2026-12-10.json`
(sha256 `b939f98a06a8fa151371537b2decc9775e8e9078674e22e22d96c091225c48f7`),
which consumed no new seeds (re-derivation of already-consumed v4 pools)
and is exploratory tier only. Findings driving selection:
- O7 leave-one-out: dropping `max_abs_x` collapses E5|n1000 (1.00→0.27)
  and E3|n10000 (.845→.615); dropping the grid-stat features
  (`axis40_stat`, `axis40_none`) is neutral-to-improving
  (E3|n1000 .8575→.8975).
- Two-sided |lam| (O6b) and Bonferroni lam∨support (O6c) both LOSE to
  registered one-sided O6 at E1 (.17/.12 vs .30): no threshold-direction
  repair exists at low dose on this statistic. NOT confirmed.

## Hypotheses (confirmatory tier, fresh seeds)
O7′ = logistic observer on features {max_abs_x, mean_x2, frac_ge1,
frac_ge2, frac_ge_Lc4} (registered 7-feature set minus the two
grid-stat features), τ = 95th pct of its null score on a FRESH plane
pool; labels trained on a FRESH eventful pool.

- **HA (instrument dominance):** at both pre-registered hot cells
  (E5|n1000, E3|n10000), Δ = P(O7′) − P(O2) > 0 with 98.75% Wald CI
  (Z=2.4977) excluding 0. ESTABLISHED iff both cells; else NOT.
- **HB (continuous-MLE parity):** |P(O7′) − P(O5)| ≤ 0.15 at all 8 cells.
  SUPPORTED iff all 8 inside; REFUTED iff any CI outside ±0.15 (same
  inside/overlap/outside logic as G4-C); else INCONCLUSIVE.
- **HC (dose monotonicity):** O7′ rate nondecreasing in E at both n.
  Any violation = HC FAIL (report-only for HA/HB).

## Tau reuse (contamination argument)
O2/O5 taus are taken from `calibration_tau_v4_attempt1_validated.json`
(sha `b8441f9238b20dd725c95af76687e9a78712009f5ce94821002e6fe010c15f22`):
they were fit and VAL-validated on plane pools before ANY v4 dose seed
was drawn, and the null law does not depend on dose, so reusing them for
new seeds at the same n is pre-registration-clean. O7′ gets entirely
fresh calibration.

## Namespaces (registered before use)
- CALIB-FIT2 ns 1200000–1211999 (plane; 6000 @n1000, 6000 @n10000)
- CALIB-VAL2 ns 1212000–1219999 (plane; 4000 each)
- TRAIN2-EVENTFUL ns 1188000–1195999 (torus; 1000 per cell)
- DOSE ns 8200–11399 (8 cells × 400; CELL_NS = 8200 + i·400, CELLS order
  E1n1000,E1n10000,E3n1000,E3n10000,E5n1000,E5n10000,E10n1000,E10n10000)
- QA only (never registered): 880000–899999 (calib 880000+, dose 890000+)

### Amendment 1 (attempt 2; committed before any attempt-2 seed)
Attempt 1 crashed on foreground timeout mid-FIT (base_stats computed
GRID400/shifted-grid/o5 statistics the O7′ slice never uses). Per seed
discipline the touched ranges ns 1200000–1211999 (FIT) and
1188000–1195999 (TRAIN) are marked consumed and will never be re-drawn;
CALIB-VAL2 ns 1212000–1219999 was reserved-but-untouched and is also
retired to keep attempt numbering clean. Attempt 2 uses fresh ranges:
FIT2 ns 1224000–1235999, VAL2 ns 1236000–1243999, TRAIN2 ns
1244000–1251999. Engine change: fast feature path for the O7′ slice —
bit-identity with the registered `o7_features(...)[COLS]` path is
ASSERTED exactly (`np.array_equal`) on the first stream of every cell in
calib, dose, and replication. Hypotheses, gates, τ-reuse, and all
protocol rules are UNCHANGED.

## Discipline
One-shot artifacts (O_EXCL); working tree CLEAN at draw time (git
assert); VAL gate = FPR band [3.5%, 6.5%] per O7′ stratum on VAL2
(no −inf escape possible: p7′ always finite; assert); if VAL fails any
stratum → halt and report (amendment before any new seed).
Attempt counter starts at 1. Scorecard + replication per v4 precedent:
X99 verification re-execution (replicate_v41.py, atol 1e-12).
