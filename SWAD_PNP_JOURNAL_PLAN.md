# SWaD-PnP journal research plan

**16 December 2026.** The [active research plan](SWAD_PNP_RESEARCH_RESET.md) narrows the next investigation to one decision in known-blur restoration. The December 15 plan below records the context for that change.

The [novelty strategy](SWAD_PNP_NOVELTY_STRATEGY.md) ranks the candidate contributions, derives the target-risk diagnostic, and sets the first feasibility gate.

## Scope and present verdict

Develop **one paper** about restoration when a recorded endpoint can be a genuinely clipped inlier or a replacement impulse. The contribution to test is the joint likelihood's paired precision and conditional measurement target in a frozen-denoiser data update. Keep sensor-reference allocation and calibration risk outside the manuscript. Their completed records are archived under `ia_pnp/real_calibration/`.

The synthetic benchmark supports SWaD-PnP over matched HQS and isolates an improvement in clipped-measurement error from the conditional target. A [matched prior-only falsification check](ia_pnp/PRIOR_ONLY_FALSIFICATION.md) further finds +2.987 dB for SWaD-PnP on all 432 frozen primary synthetic observations, with all 432 positive. On selected upper-saturated paired RAW blocks, however, prior-only leads SWaD-PnP by 3.098 dB; on 87 rendered sRGB blocks it leads by 0.523 dB. The conditional target also loses to an observed-target continuation on RAW and ties it on sRGB. This is a substantive obstacle to a broad real-sensor claim. Do not describe the captured-data result as positive likelihood validation.

## First priority: a real test of the actual mechanism

1. Secure paired scenes with original RAW code values, documented black/white levels and exposure metadata. Use a short-exposure bracket or registered burst to create a reference that remains informative at saturation. Identify persistent defects from independent dark/flat frames; if faults are injected instead, state that explicitly and keep the result separate. An existing over-exposure dataset may validate clipping but cannot validate replacement discrimination without defect labels. The [RPO source](https://github.com/whiteknight-WJN/RPO-Dataset) supplies paired exposures but its approximately 22 GB download and exposure differences need a feasibility check before use.
2. Freeze scene membership, preprocessing, saturation threshold, defect-label rule, noise estimate, observation operator, and metrics **before** scoring. Compare SWaD-PnP with HQS, an observed-target continuation using the same weighting rule, a matched prior-only path, a simple endpoint mask, a residual-weight-only control, and a faithful independent baseline. Use identical denoiser calls and reconstruction bounds. Score whole scenes and genuine clipped, replacement, and interior samples separately; resample by independent scene or camera, not crop.
3. Keep the Bayer/denoiser mismatch explicit. The current SIDD-CC diagnostic processes four planes as replicated grayscale inputs to a frozen RGB denoiser and clamps meaningful negative RAW values. A publishable RAW claim needs a stated camera-space observation model and a prior compatible with its representation, or a fully described rendering-domain task whose endpoints still match the likelihood.

**Decision gate.** On predeclared real clipped-inlier and whole-scene strata, the complete update must beat matched prior-only and the observed-target continuation without a material regression elsewhere. If that result does not occur, narrow the contribution to a simulation-specific result or revise the measurement model with a derivation and a new held-out test. Do not select a favorable subset after seeing restoration scores.

## Second priority: isolate why and when the target helps

- Reuse the frozen synthetic observations to separate identity, blur and missing-data operators at matched weights, rates, denoiser calls and pilot. Report both a single data-step difference and final restoration difference. A fixed-weight quadratic gives an exact sensitivity expression, \((A^\top W A+\lambda I)^{-1}A^\top W(t-y)\); use it to predict where target correction survives the bounded output and where blur spreads it. This is an analysis tool, not a new theorem.
- On real captures, report the fraction of actual saturated codes and the fraction of preprocessed endpoints created by black-level handling. The SIDD-CC study found 5.99% native values below zero on its fixed block panel; its [format description](https://huggingface.co/datasets/MhdMohammadi/SIDD-CC/commit/f98697fe5cb7265fd46a6514e78da0c46e9035e3) says those values are intentional.
- Check numerical approximation against an exact or high-accuracy code-domain likelihood on a small measured patch before altering the full algorithm. Change the model only if the discrepancy predicts the observed error and the revised update retains a defensible objective.

## Third priority: journal comparison and scale

- Reproduce the complete Shu et al. saturation-aware method on a compatible known-blur protocol, or document why a faithful comparison is infeasible and avoid a superiority claim. The current component-only checks do not substitute for that method. Retain the tuned Cho solver and matched-prior controls.
- Add a genuinely new scene source and a larger full-resolution panel after freezing settings on separate development scenes. Report paired scene intervals, runtime, failure cases and all conditions; keep earlier Kodak, CBSD68 and Urban exposures labeled as previously explored.
- Keep the proof scoped to the fixed-parameter data majorizer. Do not claim convergence of the finite-CG, changing-weight, DRUNet continuation without conditions that actually apply to it.

## Writing rule

The journal manuscript should state the strongest claim the results earn. Positive synthetic results and negative real transfer belong together. The current [journal source](submission/final/swad_pnp_journal.tex) reports the prior-only, observed-target and endpoint-mask diagnostics. A strong journal submission still requires real mechanism validation and a closer published-method comparison; longer text or additional simulated images alone will not close those gaps.
