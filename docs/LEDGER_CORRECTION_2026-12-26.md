# Seed-ledger correction — 2026-12-26

External pre-lock review of PREREG_v6 DRAFT (docs/reviews/
chatgpt-review-prereg-v6-2026-12-26.md, finding A5) flagged two seed ranges
consumed by the registered v5 calibration runs but not recorded in
results/seed_registry.json. Verified in-repo:

- engine/run_v5_calib.py line 155: `reserve("calib-v5-val", VAL_NS,
  VAL_NS + sum(VAL_R.values()) - 1)` reserves 4,000 seeds, but the VAL loop
  (line 160: `base = VAL_NS + CELLS.index((E,n)) * VAL_R[n]`) draws
  8 cells x 2,000 = 16,000 seeds. Consumed span 1,272,800-1,288,799
  (matches the module docstring); registry stopped at 1,276,799.
- engine/run_v5_calib2.py line 91: same bug. Consumed span
  1,290,400-1,306,399; registry stopped at 1,294,399. No downstream
  collision occurred because the next pool (calib-v5-valp2) starts at an
  explicit 1,306,400.

Impact on adjudications: none. The v5 gates used their own in-memory draws;
no seed was ever double-issued (the gaps were simply unrecorded). No v6/v7
namespace touches the gap ranges.

Action taken (append-only): two backfill entries added via the engine's own
reserve/mark_consumed path on 2026-12-26:

- calib-v5-val TAIL backfill: 1,276,800-1,288,799 (consumed)
- calib-v5-val2 TAIL backfill: 1,294,400-1,306,399 (consumed)

Registry is now contiguous over 1,252,000-1,307,999.

Also corrected (documentation only): the warp planning high-water is
4,752,255 (battery-B eval spans), not 4,656,255 as stated in the
PREREG_v6 DRAFT prose. Planning namespaces for any future battery must
resume at >= 4,752,256 or use an explicit --ns_base above that.

The archived runners are NOT edited (they are registered artifacts); the
lesson is recorded in the lane skill: reserve() must be sized by the same
enumeration the draw loop performs, never by `sum(per-cell reps)` when the
loop indexes cells multiplicatively.
