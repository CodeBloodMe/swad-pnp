# SWaD-PnP journal plan

The [proof and validation plan](SWAD_PNP_PROOF_AND_VALIDATION_PLAN.md) gives the mathematical conditions, finite-sample certification criterion, held-out experiment, and decision rules for the journal claims.

Develop one paper around restoration under mixed sensor corruptions. Use the existing SWaD-PnP manuscript, method and benchmarks as the foundation. Integrate the identifiability and calibration evidence as an explanation of when the restoration data term has enough information to support a correction.

## The contribution to earn

Characterize when scene measurements and calibration references each reduce radiance uncertainty under the same pixel and exposure budget. Connect that prediction to the error of SWaD-PnP on held-out data. The contribution would be a quantitative condition, with bounds and an empirical test, that explains **when knowing more about the sensor improves restoration enough to justify the cost of measuring it**.

Prior work already establishes censored and quantized sensor models, uncertain-channel denoising, Bayesian averaging and information-based acquisition design. The opening is a finite-sample result for a physically constrained channel with measured calibration ranges, linked to a change in actual restoration error. The current LOROS results establish a candidate regime, and the low-code alias illustrates the mechanism. [Prior art](ia_pnp/PRIOR_ART_IDENTIFIABILITY.md) · [LOROS results](ia_pnp/real_calibration/README.md)

## 1. Test the allocation before changing the algorithm

- Use the native 12-bit LOROS calibration, the existing 10 ms model and the same dim, mid and bright signal settings. Compare 64 scene and 0 reference pixels, 56 and 8, and 48 and 16. Use the same sensor family, total sample budget, reference target and scoring loss across allocations. Use the existing 10- and 8-bit coarsening as sensitivity checks.
- Compare unknown calibration with scene-only measurements, unknown calibration with observed reference pixels, and a known-sensor oracle with all 64 pixels on the scene. At each allocation, use the same likelihood estimator with its stated information set. Keep the distinction between electron exposure and white-relative radiance. Compare fixed reference response with shared response uncertainty, and give the estimator measured reference codes and the declared target specification. A true calibration parameter can enter the known-sensor oracle.
- Report worst-case and average squared error over declared calibration states with Monte Carlo uncertainty. Save per-state results. Test against a simple fixed allocation, a plug-in sensor estimate and a matched likelihood-based estimate. Track whether any gain comes from reducing sensor uncertainty or from using a different reconstruction rule.

**First deliverable.** Save the executable model, allocation table, per-state losses and interpretation in `ia_pnp/real_calibration/reference_budget/`. Use the existing calibration likelihood and provenance. Freeze the independent-camera comparison after inspecting this exploratory panel.

## 2. Turn the comparison into a finite-sample result

For an allocation r, use the joint experiment of 64−r scene codes and r reference codes. Each world uses a common sensor state for both groups. For independent pixels conditional on the state, joint Hellinger affinity is the product of the scene affinity to the power 64−r and the reference affinity to the power r. Shared reference-response uncertainty belongs in the state. If the reference response can differ across admissible worlds, include that difference in the reference likelihood and in the definition of the radiance target.

For each signal and allocation, find pairs of admissible worlds that are difficult to distinguish but differ in radiance. Use feasible pairs for lower bounds on target ambiguity and stochastic envelopes or interval exclusion for upper bounds. Compare against the matched known-sensor experiment. Then measure the actual error of an achievable estimator. A difference between two ambiguity bounds and a difference between achievable risks answer different questions.

The publishable target is a **boundary between regimes**, with enough evidence to locate it. Identify where references constrain a sensor parameter that changes the target, where shared reference uncertainty erases that advantage, and where sacrificing scene pixels costs more than calibration saves. Use photon budget, bit depth or measured calibration spread to express the boundary. Treat the Hellinger product identity and standard two-point bounds as tools. [Existing derivations](ia_pnp/THEORETICAL_RESEARCH_NOTES.md) · [Bound implementation](ia_pnp/real_calibration/bounds.py)

## 3. Check whether it survives a second camera and image restoration

- Select an independent camera with documented native bit depth and measured calibration. Fit sensor parameters on separate exposures from those used for scoring. Fix the primary target, allocations, metric and practical tolerance before scoring that camera. State how the tolerance relates to the radiometric task. Identify which evidence comes from actual captures and which comes from calibration-based simulation.
- Run a small controlled image experiment with the same frozen DRUNet, observation operator and iteration budget. Compare the original SWaD-PnP, the same method with oracle calibration, and SWaD-PnP with calibration estimated from the fixed-budget references. Use an ordinary reference-based fit as a comparator. Evaluate calibrated raw captures where target measurements are defensible, and synthetic mixed-corruption cases for controlled ground truth and separate clipping, replacement and masking strata.
- Report signed intensity bias and squared error by radiance and sensor condition, alongside image-level performance and runtime. Check that reference gains survive comparison at equal budget. Include a regime where all-scene sampling is expected to win and a sensitivity analysis for plausible sensor mismatch.

## Decision for the manuscript

| Evidence | Role in the single SWaD-PnP paper |
|---|---|
| Bounds predict when references help, the result survives a second camera, and SWaD-PnP error improves where predicted | Make the acquisition and restoration result the main journal contribution. |
| Absolute and relative radiance behave differently, and the difference replicates, with little benefit from references | Center the analysis on which restoration targets require calibration and where existing SWaD-PnP is sufficient. Claim a limit only for the validated operating ranges. |
| Effects are small, do not replicate, or cannot be separated from model mismatch | Keep SWaD-PnP as the main contribution and report the calibration study as a scoped limitation. The evidence would support an incremental methods claim. |

Codex owns the equal-budget implementation and saved results. Antigravity can review the information available to each estimator and verify a candidate second-camera dataset. Review both outputs before selecting the manuscript claim.
