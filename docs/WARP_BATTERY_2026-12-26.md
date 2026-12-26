# Warp GPU battery port — 2026-12-26

`engine/warp_cm.py` ports the v5 statistical battery (u, s2 on GRID40, s5 on
GRIDC + 200-step refine) to NVIDIA Warp 1.20.1, so planning batteries can run
at ~50x the numpy wall. It is a **planning tool only**: it never writes to
registered artifacts and never re-draws registered namespaces for anything
but re-derivation comparison.

## Seed-registry discipline (unchanged)
- Streams stay numpy-exact: `arm_stream(env, E, n, seed)` via
  `default_rng(seed)` PCG64 — bit-identical to the registered v5 path.
  Therefore the GPU lane may **re-derive** stats on already-consumed
  namespaces for free (AMENDMENT-3: identical seeds => identical streams =>
  zero cherry-pick opportunity).
- `--mode plan` draws fresh planning streams only at ns >= 4,000,000
  (`PLAN_NS`, above every historical entry), with `reserve()`/`mark_consumed()`
  per cell in the seed registry, and the artifact is labeled
  `EXPLORATORY-PLANNING` — never quotable as registered evidence.

## Structure
- `gen_group`: pure-numpy stream generation (identical to `run_v5.py` path),
  plus host-side `maxabs` and `ll0` (unwrapped plain-Gaussian denominator,
  keeps the ratio bit-identical to the registered formula).
- Kernel `ll_matrix`: one thread per (row, candidate) over the concatenated
  440-point grid; DOMAIN_VIOLATION (maxabs >= L/2) writes a sentinel.
- Kernel `ll_refine`: one thread per (row, fine step) on the 200-step
  neighbor-grid refinement around the coarse argmax.
- argmax + refine combine on host (numpy) with the same strict `>` and
  first-max tie rules as `v5_common.o5_stat_Lhat`.
- f64 throughout (no f32 shortcuts) — this is what the atol gate checks.

## Fidelity gate — PASSED 2026-12-26
Re-derived the full committed v5 dose artifact (`followup_v5_2026-12-11.json`,
40 cells x 400 rows = 16,000 rows) on two hosts:

| host | device | wall | stat-mismatch (atol 1e-9) | decision flips | worst abs-ds2 | worst abs-ds5 |
|---|---|---|---|---|---|---|
| hub | RTX 5090 cuda:0 | 22.6 s | 0 | 0 (d_O1/d_O2/d_O5) | 2.55e-14 | 2.62e-14 |
| X99 | A4000 cuda:0 | 74.4 s | 0 | 0 | 2.55e-14 | 2.62e-14 |

Cross-host worst-deltas are byte-comparable; decision flags bit-identical.
Logs: `results/warp_fidelity_5090_2026-12-26.log`,
`results/warp_fidelity_a4000_2026-12-26.log`.

## Usage
```
# hub (venv with warp+numpy; CM_ENGINE optional)
python engine/warp_cm.py --mode verify --device cuda:0
python engine/warp_cm.py --mode plan --reps 2500 --device cuda:0

# X99
CM_ENGINE=$HOME/research/cm-v5/engine \
  ~/research/warplane/.venv/bin/python ~/research/warplane/warp_cm.py \
  --mode verify --device cuda:0
```
Before trusting any new-GPU-host run, re-run `--mode verify` there first; the
fidelity gate is the acceptance test.

---

## Addendum 2026-12-26 pm — planning batteries + external-review amendments

### Battery A — E1.0-E3.0 frontier densification (DONE, exploratory)
`warp_plan_e1frontier.json`: 5 envs x {E1.0,1.5,2.0,2.5,3.0} x {n1000,n10000},
reps=4000/cell, wall 271.7 s on the 5090 (~10 min numpy-equivalent).
All 24 plane-null FPRs in [3.5, 6.5]% band (bookkeeping note: 24 plane FPR
values = 8 cells x 3 arms, not 30 as first stated in chat). Max |planning -
v5 registered| detection-rate difference 4.81 pp across 120 comparisons,
consistent with Monte-Carlo noise at these rep counts.

Key shape findings (all exploratory):
- O1 shows a hard saturation cliff E2.5 -> E3.0 at n=10000 (0.38 -> 1.000
  in every bounded-domain env): O1 = `2*max|x| <= tau` is deterministic
  once the fundamental domain L(E,n) drops below tau. The analytically
  predicted saturation boundary and the measured one should be reconciled
  before quoting (external review's closed-form table gives ~90% at E3.0
  n10000 where we measure 100%; at least one side has a boundary-direction
  slip - flagged as open).
- O2 is NON-monotone in E (peak ~0.68 at E2.5|n1000, falls back at E3.0)
  tracking GRID40 candidate crossings; isotonic smoothing of O2 power
  would be inappropriate.
- The most informative region for the support-vs-period question is
  E2.5-E3.25, not E1 as originally framed.

### tau disclosure + fix
Battery A ran before the tau amendment: due to `E1.0` vs `E1` key forms and
fractional E, ALL frontier cells used on-demand 2000-row planning pools for
taus (not the frozen registered taus). External review then established
that registered O1/O2/O5 taus are STRUCTURALLY E-invariant (verified
identical across registered E in the validated tau file). Patched:
`--mode plan` now inherits frozen v5-attempt-2 taus per n for non-registered
E; TAUPOOL draws removed. Battery A FPR band results bound the tau noise
impact (all in band), but Battery A power curves carry planning-tau
quantile noise (~0.5 pp scale) and remain exploratory.

### Battery B — joint-rule power (RUNNING)
`warp-plan-rulepower`: plane egrid {1,2,3,4,5} x {n1000,n10000} with the
8-pattern joint-hit histogram per cell (reps=8000), plus matched env cells,
to build alpha-calibrated composite rules (union / AND / median-of-3 via
max-T null calibration) instead of unadjusted unions. External review's
independent re-derivation from the v5 artifact: unadjusted O1∪O5 FPR
~7.7%/6.5% (54% alpha inflation at n1000) - unions must be their own
calibrated observer, NO-GO as raw confirmatory superiority claims.

### External (ChatGPT 6.3-Astra) methodology review - actions taken
1. `v5_common.mcnemar_p` overflowed (OverflowError / spurious p=0) at
   discordant counts >~1000 - the scale of these batteries. Fixed via exact
   Fraction scaling; verified bit-identical for all small-count registered
   values (registered adjudications unchanged).
2. `v3_common` registry: read-check-update was race-prone and shared one
   tmp name; now O_EXCL lock + per-pid tmp + vanish-guard (refuses silent
   re-init). Verified 155 committed entries had zero overlaps (batteries A/B
   ran sequentially, one writer, no exposure).
3. Fidelity gate now fail-closed: nonzero exit + machine-readable
   `warp_fidelity_*` PASS artifact (rows/expect_rows, mismatches, flips,
   worst deltas, tau-file sha, device/warp/numpy versions). Planning is
   meant to check for a PASS record for its host.
4. RESULTS_v5 erratum appended: "plane strata in-band everywhere" was too
   strong for dose-seed re-measurement (three 6.75% values vs [3.5,6.5]
   band); registered CAL-validation PASS and all gate verdicts unchanged.
5. Raw-stat preservation (per-row u,s2,s5,valid,seed) adopted as the
   default for future planning batteries so thresholds/rules can be
   re-derived without new draws (the 8-pattern histogram alone cannot
   reconstruct alternative thresholds or max-T statistics).
