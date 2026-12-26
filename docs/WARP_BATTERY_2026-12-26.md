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
