# SWaD-PnP journal proof and validation plan

## One paper and one main claim

Use SWaD-PnP as the restoration method and the existing manuscript as the foundation. Bring the identifiability and calibration work into the same paper. The claim to test is that **under a fixed acquisition budget, the sensor model predicts when measuring a calibration target reduces radiance error enough to justify giving up scene pixels**. Then test whether that prediction transfers to image restoration with SWaD-PnP.

Four measured LOROS calibration states already show that uncertainty in the sensor can enlarge the range of plausible electron exposures. The result becomes much smaller for white-relative radiance when the reference response is fixed. The current evidence establishes neither an optimal reference allocation nor an end-to-end restoration gain. Low-code aliases motivate the analysis. The main experiments use native sensor depths. [Journal roadmap](SWAD_PNP_JOURNAL_PLAN.md) · [Calibration evidence](ia_pnp/real_calibration/README.md) · [Prior-art comparison](ia_pnp/PRIOR_ART_IDENTIFIABILITY.md)

## 1. Specify the experiment before estimating its value

- **Acquisition.** In a flat patch of N recorded pixels, assign N−r to the scene and r to a reference. Start with N=64, r∈{0,8,16}, 10 ms and native 12-bit LOROS. Use the same exposure and budget for every arm. An in-frame reference is assumed to occupy pixels outside the scene patch of interest. For image experiments, keep the reconstruction target identical across arms. If a design hides part of that target, model those hidden pixels explicitly.
- **Parameters and targets.** Share gain, bias, read noise, dark current and any declared global contamination parameters across both groups within a world. Include uncertainty in reference illumination or response as a shared parameter rather than independent pixel noise. Analyze expected signal electrons and white-relative radiance as distinct targets. For the relative target, identify whether a known reference response actually changes with the sensor parameters so the model represents gain cancellation correctly.
- **Information.** Every practical arm sees only its own codes, metadata and the same calibration information available at inference. A known-sensor oracle sees the true sensor parameters and uses all N scene pixels. The oracle for white-relative radiance must state whether it also knows the reference response. Add a same-allocation oracle if needed to isolate the loss from giving up scene pixels.
- **Operating range.** Use the measured LOROS family for the first model. Use the continuous calibration envelope as a sensitivity analysis. For mixed-corruption extensions, declare the replacement law, clipping and quantization order, and mask model. Use documented parameter ranges where measured. Report unmeasured replacements as controlled stressors. Evaluate fewer effective scene samples and alternate clipping thresholds where supported.

## 2. Derive a local rule for whether references are worth a pixel

Write the per-scene-pixel Fisher information for scalar target x and nuisance vector θ as blocks a, b, C. Write D for the nuisance information per reference pixel. The reference likelihood is independent of x conditional on θ. In an interior regime with positive code probabilities, define the efficient information by

```text
I_eff(r) = min_v [(N−r)(a − 2 bᵀv + vᵀCv) + r vᵀDv].
```

The formula follows by projecting the target score off the nuisance score in the joint experiment. The minimum of affine functions of r is concave. For positive definite C, v₀=C⁻¹b is the unique minimizer at r=0. Differentiating the optimized value there gives

```text
I_eff′(0+) = v₀ᵀDv₀ − (a − bᵀC⁻¹b).
```

The first term is reference information in the nuisance direction that confounds the scene estimate. The second is the efficient information from the scene pixel being replaced. In the continuous allocation relaxation, a positive derivative identifies a local reason to allocate some reference pixels. A nonpositive derivative rules out an increase in this local criterion over the interval where the model applies, by concavity. Evaluate integer allocations directly. When C is singular, use the variational formula. Near saturation, model boundaries and exact aliases, use the finite-sample comparisons below. A local Fisher rule alone does not establish reconstruction risk.

Derive this proposition with explicit regularity conditions, check derivatives against finite differences of the exact digitized likelihood, and test two controls. D=0 should yield no information benefit from references. A known-channel control should account for the loss of scene pixels alone. This proposition applies existing information geometry. The prospective contribution is a validated, sensor-specific regime boundary and its finite-sample implications.

## 3. Prove the finite-sample claim with bounds on both sides

For each allocation let R*(r) be the smallest worst-case squared error over estimators using that allocation and the declared calibration family. Use the same target interval and family when comparing allocations.

1. **Lower bound.** Search pairs of worlds with separated clean targets and similar observation laws. With m=N−r scene pixels and r reference pixels, the joint affinity is A_scene^m × A_reference^r, given conditional independence and homogeneous pixels in each group. Use the exact digitized likelihood and the existing bounded Poisson evaluation. Convert Hellinger distance to an upper bound on total variation. A pair at target separation d gives the standard lower bound d²(1−TV)/4. If pairwise bounds are loose, also evaluate finite-support Bayes risks with a declared prior, with numerical error controlled.
2. **Upper bound.** Fix a reproducible estimator and bound its worst-case risk over the same family. Start with a likelihood estimator based on scene and reference histograms or their sums. Use exact enumeration or structured convolution on a tractable case. A rule based on a coarsened statistic is still an achievable rule for the full experiment. On a continuous parameter class, cover it by cells and bound movement from each representative using TV for the data law and target displacement for squared loss. For a clipped estimator on a target interval of diameter B, the corresponding error terms are bounded by B² times TV and 2B times the target displacement. If Monte Carlo replaces exact summation, report simultaneous confidence bounds for the sampled states and label the strength of the resulting risk statement.
3. **Certification.** A finite-sample win is established for the model class when the upper bound at an allocation with references is below the lower bound with all scene pixels. The reverse comparison certifies an all-scene advantage. Require separation after accounting for numerical error. If the risk brackets overlap, report the achieved estimator comparison with its uncertainty and leave the minimax claim open. Keep comparisons of the Hellinger ambiguity radius distinct from comparisons of minimax risk.
4. **Check failure cases.** Vary reference response, gain, scene signal, quantization depth, clipping and nuisance ranges. Test response–gain cancellation for the relative target. Report where the Fisher indicator predicts the wrong winner at finite N. Use at least one regime where the reference measures little of the nuisance direction that matters and one where many scene observations alone remain ambiguous.

Save witness pairs, calibration states, affinity values, solver settings, risk brackets and tolerances in machine-readable outputs. A pointwise upper bound for a curve at fixed clean intensity must declare what the estimator knows about that intensity. Use a nontrivial estimation interval, since a rule told the exact target could simply return it.

## 4. Lock the evaluation and test it on independent data

| Stage | What to measure | What makes it fail |
|---|---|---|
| Exploratory LOROS simulation | Per-state and worst-case radiance risk for r=0,8,16. Compare the Fisher prediction, ambiguity radius and achieved risk. Use fixed and uncertain reference response. | The apparent benefit comes from an oracle reference, unequal budgets, an inconsistent target scale, or vanished performance after reference uncertainty is included. |
| Independent camera replication | Choose one public dataset with native bit depth, raw calibration measurements, independent evaluation captures and a defensible target. Separate calibration exposures from evaluation exposures. Freeze the chosen allocation, primary metric, operating ranges and practical effect threshold before inspecting held-out outcomes. | The proposed effect is below application relevance or appears only on the exploratory camera. |
| SWaD-PnP image experiment | Feed reference-based calibration into the existing data term. Match scene, operator, DRUNet, iterations, tuning budget and random corruption draws across methods. Compare the pilot, existing SWaD-PnP, a simple calibration plug-in, a matched likelihood baseline and oracle calibration. First use known synthetic ground truth, then use raw captures with an independently established reference where available. | The bound describes a flat-patch effect with no measurable consequence for the image task, or a simpler baseline matches the gains. |

Use paired comparisons and report effect sizes and intervals. For real acquisitions, use independent images, sessions or cameras as the resampling unit that matches the claim. Pixels within one image do not establish cross-camera generalization. Report radiance error and bias as the primary metrics for the calibration claim. Retain PSNR and SSIM for comparison with the existing restoration evidence. Include per-regime losses, failure examples and runtime. Document the extent of any simulator-to-camera mismatch.

## 5. Keep the algorithmic claim tied to the evidence

Feed reference information into the existing likelihood and pilot estimation wherever possible. This creates an interpretable comparison against SWaD-PnP with estimated or known sensor parameters. Elevate an additional correction only if it improves a declared loss on held-out data and a simpler plug-in or model-averaging control falls short.

The existing split updates support a descent argument for their stated data objective under the corresponding assumptions. Any claim about convergence of the full DRUNet iteration requires independent assumptions and proof. For the journal manuscript, show how the calibration mechanism changes the data update and test the final reconstructed image separately. [Existing data-step derivations](ia_pnp/THEORETICAL_RESEARCH_NOTES.md)

## 6. Manuscript, evidence and stopping rules

| Evidence reached | Claim to write in the single paper |
|---|---|
| A risk comparison is certified in at least one declared operating regime, an independent camera reproduces the direction, and SWaD-PnP exhibits a meaningful effect | Lead with the sensor-specific allocation criterion and its restoration consequence. Give the decision regime, proof assumptions and failure regimes equal visibility. |
| A repeatable absolute-versus-relative contrast survives, with weak evidence that references improve image restoration | Present the calibrated recoverability bound as an analysis of SWaD-PnP's operating limits. Frame the measured effect at the validated calibration and acquisition settings. |
| The advantage disappears under plausible reference uncertainty or independent data | Retain a single SWaD-PnP methods paper. Include a concise calibration limitation supported by the measured negative result. |

The manuscript should open with the restoration problem and mechanism, then develop the sensor limitation, allocation result and corresponding tests. Use one regime diagram to link signal level or calibration spread to the preferred allocation. Place the proof details, frozen SWaD-PnP runs, acquisition metadata, calibration source checksums, held-out split, full per-case outputs and reproduction commands in the supplementary or companion package. Update the closest-prior comparison against the final theorem statement before making a priority claim.

## Immediate execution

Codex owns the equal-budget LOROS experiment. Save its configuration, code, per-state losses and summary under `ia_pnp/real_calibration/reference_budget/`. Before it is used for paper claims, compare the table with the local rule and check at least one finite-sample witness and achievable risk bound. Antigravity can review which information each estimator receives and verify an independent dataset. The next progress entry should state whether added references helped, where that conclusion failed, and which claim is still testable.
