# External adversarial review — ChatGPT share `t_6b1ae83e99e88191aa5b677eb5c3ff62`
Date received: 2026-12-10 (Discord thread). Reviewer: ChatGPT (user "Dot" lane), read-only;
reviewer states it compared fe9ecf5..0a8ec4a (17 commits), inspected source, prereg,
calibration artifacts, seed registry, results, and regrouped recorded observations
without rerunning simulations. Extracted via Agent Browser (visible page text only,
per Visible-Only Rule). Verdicts by repo agent below each finding.

## Findings and repo-agent verification

| # | Finding | Reviewer priority | Verified against code? |
|---|---------|-------------------|------------------------|
| 1 | S-arm tail mismatch: calibrate validates u >= tau_S, runner detects u <= tau_S | Critical | CONFIRMED — run_v3_calib.py:97 (tau=95th pct of u under null) vs run_v3.py:96 (`detect_sup = u <= tau`); VAL S-stratum measured the >= tail (~5% by construction), i.e. a rule the experiment never executes |
| 2 | Grid resonance: E5/n1000 splits 79/79 det (smallest admissible candidate 11.0161) vs 74/321 (12.0398); E3/n10000 236/239 vs 0/161 | High | PLAUSIBLE competing explanation (grouping of committed artifact); registered G1 falsification stands for the registered detector; generalization to "n is load-bearing for accessibility" not yet licensed |
| 3 | Known-L baseline: conditional calibration infeasible != detection infeasible; unconditional NP support test at E=5 has P_Q(all inside)=(1-E/n)^n~0.67%<5% => ~100% power possible | High | CONFIRMED math; amendment-2 text in calibration artifact already prints the structural inside-probability; RESULTS wording needs the distinction |
| 4 | Support-arm 100% detection is null-FPR ~95%, not a 5%-level detector | (follows from 1) | CONFIRMED |
| 5 | Paired result = sensitivity to intervention, not unique identification of wrap mechanism; includes multi-event seeds, so not a "single-event effect" | Qualification | ACCEPTED as scope limit on C1 wording |
| 6 | Replication used 1e-12 float tolerance; call it "numerically reproducible", not "bit-identical"; did not check all 411 individual paired deltas | Medium | CONFIRMED — replicate_v3.py:49,78,88 use atol=1e-12 (bool/int fields exact; paired deltas only via gate stats) |
| 7 | Paired artifact stores differences but not individual scores+seed ids | Medium | CONFIRMED |
| 8 | Threshold schema can accept empty validation-strata list when verdict PASS | Medium | PLAUSIBLE; fix in v4 schema |

## Reviewer's v4 proposal (observer battery)
O1 corrected support-only; O2 registered 40-pt grid; O3 fine grid; O4 randomly
shifted log grid; O5 continuous likelihood optimization; O6 known-L optimal test
(information-theoretic reference); O7 learned neural estimator. Same streams to
each observer; each independently calibrated to the same nominal FPR. Central
question: given identical observations O, how much does inference architecture
I_theta determine whether form F becomes accessible (F_hat = I_theta(O))?

Reviewer's conceptual frame: four levels — ontological existence / informational
accessibility / representational accessibility / operational detection.
