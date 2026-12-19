# SWaD-PnP — International Conference Research Development and Validation

For the current journal investigation, start with the [16 December single-question research plan](SWAD_PNP_RESEARCH_RESET.md). This file documents the original conference program.

## 1. Role and objective

Act as a senior digital image processing researcher, statistical modelling expert, numerical optimization specialist, PyTorch engineer and critical IEEE ICIP reviewer.

You are responsible for improving my existing research project:

**SWaD-PnP: Censoring-Aware Plug-and-Play Restoration with Replacement Impulses**

The objective is to develop a genuinely novel, mathematically rigorous, experimentally reproducible and publication-quality research paper suitable for a reputable international image processing conference such as IEEE ICIP or ICASSP.

Do not merely improve the writing, increase the manuscript length or generate impressive-looking results. Improve the actual scientific contribution and validate it through executable experiments.

Target the scientific quality of a strong international conference submission, without assuming or guaranteeing acceptance.

## 2. Existing research context

The current revised manuscript contains:

- A clipped heteroscedastic Gaussian measurement model.
- Uniform replacement impulses.
- Salt-and-pepper replacement impulses.
- A unified continuous-discrete mixture likelihood.
- Posterior inlier probabilities.
- Conditional pre-clipping latent measurement targets.
- A quadratic majorization–minimization formulation.
- Frozen DRUNet as the plug-and-play prior.
- Weighted data updates.
- Preconditioned conjugate-gradient optimization.
- Haar-based noise calibration.
- EM-based mixture probability estimation.
- Experiments on 24 Kodak image crops.
- Comparisons against HQS, gated ROAD, IRLS, WLS and attribution controls.
- A reported mean improvement of approximately 0.50 dB over gated ROAD across four impulse conditions.
- A reported paired 95% bootstrap confidence interval of +0.34 to +0.72 dB.

Treat these reported results as existing claims requiring verification against the repository and raw experimental data.

The central scientific contribution is the distinction between genuine sensor clipping and replacement impulses through joint posterior reliability estimation and latent measurement target correction.

Preserve this central research direction unless a verified mathematical error, established prior work or strong experimental evidence requires modification.

Do not unnecessarily replace the entire algorithm.

## 3. Non-negotiable research integrity requirements

- Never fabricate experimental results, citations, references, numerical values, execution logs or statistical measurements.
- Never present estimated performance as measured performance.
- Never claim that an experiment was completed unless it was actually executed successfully.
- Never hide negative results or cases where competing methods perform better.
- Never tune hyperparameters using the final held-out test datasets.
- Never claim that a method is the first of its kind without adequate literature verification.
- Never misrepresent a simplified baseline as the complete published method.
- Never claim global convergence without a valid proof.
- Never generate manuscript tables using manually invented numbers.
- Never prioritize PSNR improvements over scientific validity.
- Preserve the original implementation, manuscript and experimental results.
- Document all assumptions, limitations, changes and failed experiments.

If an experiment contradicts the research hypothesis, report the contradiction and investigate its cause.

## 4. Phase 0 — Repository audit and research preservation

Before making substantive modifications:

1. Inspect the current repository structure.
2. Locate the latest manuscript, LaTeX source, Python implementation, datasets, model checkpoints, configurations and experimental results.
3. Identify which components are implemented, tested, incomplete or missing.
4. Verify whether the current manuscript results can be reproduced from existing raw data.
5. Identify unused files, duplicate implementations, hardcoded metrics and undocumented parameters.
6. Preserve the current implementation using Git or a non-destructive versioned archive.
7. Record the current code version and experimental configuration.
8. Inspect the available GPU, CUDA version, PyTorch environment, RAM and storage.

The expected hardware is an NVIDIA Quadro T1000 with approximately 4 GB VRAM. Verify the actual environment.

Create:

- RESEARCH_PLAN.md
- RESEARCH_PROGRESS.md
- INITIAL_AUDIT.md
- EXPERIMENT_MANIFEST.json

Maintain these files throughout the project.

## 5. Phase 1 — Mathematical verification

Independently derive and verify the complete proposed mathematical framework.

### Measurement model

Verify:

- Clipped Gaussian likelihood at both endpoints.
- Interior Gaussian probability density.
- Continuous-discrete dominating measure.
- Uniform replacement likelihood.
- Salt-and-pepper replacement likelihood.
- Mixture normalization.
- Conditional independence assumptions.
- Heteroscedastic Gaussian approximation to Poisson–Gaussian noise.
- Correct treatment of missing observations.

Clearly distinguish physical sensor noise from its Gaussian approximation.

Investigate how quantization affects the distinction between exact endpoints and interior observations.

### Posterior probabilities and latent targets

Independently derive:

- Posterior inlier probability.
- Posterior replacement probabilities.
- Lower-tail truncated Gaussian conditional mean.
- Upper-tail truncated Gaussian conditional mean.
- Conditional latent variance.
- EM mixture probability updates.

Check all signs, denominators, normalization factors and limiting cases.

### Majorization–minimization

Verify Proposition 1 using Jensen's inequality or an equivalent EM argument.

Establish precisely:

- Majorization inequality.
- Equality at the reference point.
- Gradient consistency where applicable.
- Required assumptions.
- Which quantities must remain fixed.
- Whether the quadratic subproblem is convex.
- Whether the proximal term ensures positive definiteness.
- What theoretical guarantees survive approximate PCG updates.

Do not confuse data-term majorization with convergence of the complete PnP algorithm.

### Numerical stability

Implement or verify stable evaluation of:

- Gaussian log-CDF.
- Inverse Mills ratios.
- Log-domain mixture probabilities.
- Log-sum-exp normalization.
- Very small mixture proportions.
- Extremely small noise variances.
- Large standardized residuals.

Avoid arbitrary numerical clipping unless its consequences are documented.

### Mathematical unit tests

Create executable tests covering:

- Likelihood normalization.
- Posterior normalization.
- Conditional mean correctness.
- Numerical majorization inequality.
- Tangency at the reference point.
- Finite-difference gradient verification.
- Identity-operator closed-form solutions.
- Weighted linear-system correctness.
- PCG agreement with direct solutions on small problems.
- Extreme saturation.
- Zero impulse probability.
- High impulse probability.
- Missing observations.
- NaN and infinity detection.

Use float64 reference calculations where appropriate.

Save derivations and test results in MATHEMATICAL_VERIFICATION.md.

## 6. Phase 2 — Comprehensive novelty investigation

Conduct a rigorous literature review using accessible original publications and authoritative scholarly sources.

Investigate:

- Censored Gaussian mixture models.
- Tobit and censored regression.
- Robust EM-based image restoration.
- Clipping-aware image denoising.
- Saturation-aware image deconvolution.
- Bayesian restoration under clipped measurements.
- Replacement impulse noise modelling.
- Poisson–Gaussian image restoration.
- Robust plug-and-play methods.
- IRLS-PnP.
- Mixed-noise PnP restoration.
- Spatially weighted data fidelity.
- Latent measurement estimation.
- Majorization–minimization for censored observations.

Prioritize the closest competing methods rather than collecting irrelevant citations.

For every important publication, record:

- Verified title and authors.
- Publication venue and year.
- DOI, arXiv identifier or official publication URL.
- Measurement model.
- Optimization approach.
- Treatment of clipping.
- Treatment of replacement impulses.
- Use of latent measurement targets.
- Use of plug-and-play priors.
- Similarities and differences relative to SWaD-PnP.

Create a detailed novelty comparison matrix.

Determine whether the central contribution is:

A. A genuinely distinct formulation.

B. A meaningful extension of an existing method.

C. An application of established mathematics to a previously insufficiently studied restoration problem.

D. Insufficiently novel for the intended conference.

If substantial prior overlap exists, identify the smallest scientifically meaningful extension rather than adding arbitrary algorithmic complexity.

If internet access is unavailable, document the limitation. Do not invent references or pretend the literature review is complete.

Create LITERATURE_REVIEW.md and NOVELTY_MATRIX.md.

## 7. Phase 3 — Direct validation of the central scientific hypothesis

This is the highest-priority experimental contribution.

The paper claims that genuine sensor clipping and replacement impulses should be treated differently.

Design experiments that directly test this claim instead of relying exclusively on final PSNR.

Modify the synthetic corruption generator to preserve:

- Ground-truth genuine clipping masks.
- Ground-truth uniform replacement masks.
- Ground-truth salt-and-pepper masks.
- Final observation component labels.
- Pre-clipping latent measurements.
- True noise variance maps.
- True mixture probabilities.
- Missing-observation masks.

These ground-truth quantities must be used only for evaluation and explicitly labelled oracle experiments.

Handle overlapping clipping and replacement events correctly according to the corruption-generation order.

Evaluate whether the posterior probabilities distinguish genuine clipped measurements from endpoint replacement impulses.

Report:

- Precision.
- Recall.
- F1-score.
- AUROC.
- AUPRC.
- Brier score.
- Probability calibration.
- Genuine clipping retention.
- False rejection of genuine measurements.
- False acceptance of replacement impulses.

Evaluate endpoint observations separately from all observed pixels so that easy interior observations do not artificially inflate discrimination metrics.

Use development-set-selected thresholds for threshold-dependent metrics.

Compare against:

- ROAD.
- Gated ROAD.
- Residual-magnitude weighting.
- Smooth IRLS weighting.
- Clipped-inlier-only model.
- Mixture model without latent-target correction.
- Full SWaD-PnP.

For methods that do not produce calibrated probabilities, report ranking metrics or use a separately fitted development-set calibration procedure.

Generate:

- Ground-truth clipping masks.
- Ground-truth replacement masks.
- Predicted replacement probability maps.
- Posterior inlier reliability maps.
- Latent target correction maps.
- Precision–recall curves.
- ROC curves.
- Reliability calibration diagrams.
- Representative failure cases.

Measure reconstruction error separately for genuinely clipped pixels, replacement pixels and ordinary inliers.

For blurred observations, distinguish measurement-space error from image-space reconstruction error.

Determine whether improved discrimination actually explains improved restoration.

## 8. Phase 4 — Fairness corrections and solver validation

Investigate the different clipping policies currently used by the uniform FFT and weighted PCG paths.

The manuscript describes clipping to [0,1] in one path and bounding to [-0.2,1.2] in another.

This is a potential experimental confound.

Run matched-policy comparisons.

Quantify the independent effects of:

- Output clipping.
- Solver choice.
- Spatial weighting.
- Latent-target correction.
- Replacement probability estimation.
- Denoiser conditioning.
- Continuation schedule.

Compare PCG iteration counts of 1, 3, 5, 10 and 20.

Measure:

- Linear-system residual.
- Quadratic objective.
- PSNR.
- SSIM.
- Runtime.
- Peak GPU memory.

Verify the FFT preconditioner and adjoint operator, including asymmetric motion kernels.

Compare against an accurate reference solution on small problems.

Justify the final PCG iteration budget using measured quality–runtime trade-offs.

## 9. Phase 5 — Expanded experimental benchmark

The current evaluation on 24 central Kodak crops is insufficient to establish broad generalization.

Use independent development images and held-out test datasets.

Target datasets:

- Kodak24.
- CBSD68.
- Urban100.
- McMaster development images.

Use full images where computationally feasible. If cropping or tiling is necessary, document the policy and validate boundary effects.

Before evaluating final test datasets, freeze the method, parameters, baselines and primary statistical comparisons.

Retain the seven existing corruption conditions:

1. Gaussian denoising.
2. Shot-plus-read denoising.
3. Shot-plus-read with salt-and-pepper replacement.
4. Shot-plus-read with uniform replacement.
5. Motion blur with Gaussian noise.
6. Masked motion blur with salt-and-pepper replacement.
7. Masked motion blur with uniform replacement.

Add carefully selected severity experiments involving:

- Different genuine clipping fractions.
- Different impulse replacement probabilities.
- Different Gaussian noise levels.
- Different Poisson peak values.
- Different read-noise levels.
- Different missing-observation fractions.
- Different motion kernels and orientations.
- Simultaneous uniform and endpoint replacements.

Measure actual clipping fractions rather than assuming nominal exposure settings produce exact fractions.

Use at least three independent corruption seeds for the primary comparisons where feasible.

Avoid an unnecessarily expensive full factorial experiment. Prioritize experiments that directly test the scientific hypothesis.

Run a small development-set smoke test before launching large benchmarks.

All competing methods must receive identical corrupted inputs, evaluation masks and reference images.

## 10. Phase 6 — Strong competing methods

Retain the existing controlled comparisons:

- HQS.
- Gated ROAD.
- IRLS.
- WLS.
- No latent-target correction.
- No replacement modelling.

Additionally investigate and implement, where applicable:

- Original SWaD-PnP.
- ROAD4 plus DPIR.
- Median preprocessing plus DPIR.
- A relevant published robust PnP method.
- A relevant published clipping-aware restoration method.
- A relevant published mixed-noise restoration method.

Select the closest scientifically meaningful baselines based on the verified literature review.

Prefer official implementations when available and compatible.

Clearly label adaptations and explain any differences from published algorithms.

Use fair development-set tuning.

Report both matched-denoiser-call comparisons and appropriately tuned method comparisons where practical.

Do not deliberately weaken competing methods.

If a published baseline cannot be reproduced because of missing code, unavailable weights, incompatible assumptions or hardware constraints, document the exact reason.

## 11. Phase 7 — Oracle experiments, ablation and calibration

Perform controlled ablations that isolate the contribution of each component.

Evaluate:

- Uniform least-squares fidelity.
- Variance-only weighting.
- Posterior reliability without latent correction.
- Latent correction without replacement modelling.
- Full proposed method.
- Oracle noise variance.
- Oracle mixture probabilities.
- Oracle component labels.
- Frozen versus updated calibration.
- Different pilot reconstruction qualities.

Oracle experiments are diagnostic references, not deployable methods or guaranteed performance upper bounds.

Investigate:

- Accuracy of estimated replacement rates.
- Accuracy of estimated noise variance.
- Sensitivity to EM initialization.
- Number of EM iterations.
- Sensitivity to pseudocounts.
- Sensitivity to noise variance bounds.
- Texture-induced calibration errors.
- Sensitivity to pilot reconstruction errors.
- Sensitivity to continuation parameters.
- Sensitivity to denoiser call counts.

Pay particular attention to the observation that the clipped-inlier-only variant performs slightly better in some impulse-free conditions.

Investigate whether unnecessary replacement modelling causes this regression.

Consider a statistically justified mechanism for suppressing unnecessary mixture components only if development-set evidence supports it.

Do not introduce new components simply to increase apparent novelty.

## 12. Phase 8 — Statistical analysis

For primary restoration experiments, report:

- Mean PSNR.
- Mean SSIM.
- LPIPS where feasible and appropriate.
- Median performance.
- Standard deviation.
- Lower-tail performance.
- Per-image win rate.
- Paired mean differences.
- Paired 95% confidence intervals.
- Runtime.
- Peak GPU memory.

Define the primary hypothesis and primary comparison before final testing.

Use photograph-level paired bootstrap resampling that preserves repeated-seed dependence.

Do not incorrectly treat repeated corruptions of the same photograph as independent photographs.

Report uncertainty across noise realizations.

Apply appropriate multiple-comparison corrections when making multiple confirmatory statistical claims.

Distinguish statistical significance from practical significance.

Generate all manuscript tables automatically from saved raw experimental results.

## 13. Phase 9 — Real-world relevance

Investigate whether a controlled real-camera or RAW-image experiment is feasible.

Potential experiments include:

- Different exposure levels.
- Genuine sensor saturation.
- Repeated captures.
- Realistic shot-plus-read noise.
- Controlled injected replacement impulses.
- Carefully defined reference images.

Do not describe synthetic replacement impulses as naturally occurring sensor defects.

Do not claim validation on real sensor data unless such data has actually been evaluated.

If real-world experiments are not feasible, strengthen the synthetic evaluation and explicitly explain the limitations of processed RGB images as a sensor-noise surrogate.

## 14. Phase 10 — Reproducibility and computational efficiency

Optimize the research pipeline for the available GPU and limited ChatGPT Plus Codex usage.

Requirements:

- Use standalone Python experiment scripts.
- Support resumable experiments.
- Cache unchanged corrupted observations.
- Cache shared pilot results when scientifically valid.
- Avoid repeating completed experiments.
- Use deterministic seeds.
- Save per-image and per-seed results.
- Save complete experimental configurations.
- Record checkpoint identifiers and dataset versions.
- Record code commit identifiers.
- Record environment dependencies.
- Use synchronized GPU timing.
- Measure actual peak GPU memory.
- Avoid unnecessary GPU memory consumption.
- Validate tiled inference against untiled inference when feasible.
- Do not silently change numerical precision or evaluation settings.

Estimate runtime and storage requirements before launching large experiments.

Provide commands that allow long-running benchmarks to execute directly from the terminal without continuous Codex interaction.

Create a lightweight smoke-test command and a full benchmark command.

Maintain RESEARCH_PROGRESS.md so that work can resume in a fresh Codex session without repeating the entire repository audit.

## 15. Phase 11 — Publication-quality manuscript

After scientific validation, rewrite the manuscript into a complete conference paper.

Follow the actual target venue's current formatting requirements and page limit if they can be verified.

Do not assume every IEEE conference uses the same page limit.

Use an appropriate structure:

1. Title.
2. Abstract.
3. Introduction.
4. Explicit research contributions.
5. Related work.
6. Measurement model.
7. Proposed censoring-aware PnP formulation.
8. Mathematical proposition and proof.
9. Complete reconstruction algorithm.
10. Experimental setup.
11. Quantitative results.
12. Direct clipping-versus-replacement validation.
13. Ablation and calibration analysis.
14. Computational analysis.
15. Failure cases and limitations.
16. Conclusion.
17. References.

The manuscript should clearly answer:

- What real problem is being solved?
- Why are existing approaches insufficient?
- What is scientifically distinct about the proposed method?
- Why is the formulation mathematically valid?
- Does the method directly distinguish clipping from replacement?
- When does the method improve restoration?
- When does it fail?
- Are the comparisons fair?
- Can independent researchers reproduce the results?

Use restrained, precise academic language.

Avoid unsupported terms such as revolutionary, groundbreaking, state-of-the-art, universally superior and guaranteed convergence.

Include a clear algorithm pseudocode.

Create publication-quality figures showing:

- Measurement corruption process.
- Censoring and replacement mechanisms.
- Posterior reliability estimation.
- Latent target correction.
- Complete PnP reconstruction pipeline.
- Quantitative comparisons.
- Clipping severity analysis.
- Probability calibration.
- Solver convergence.
- Qualitative restoration examples.
- Representative failure cases.

Use consistent image crops and display scaling.

Generate figures from actual data.

Verify every reference and numerical claim.

Follow the target venue's AI-use disclosure, authorship and double-blind submission policies.

Compile the final LaTeX manuscript and visually inspect every PDF page for formatting issues.

## 16. Phase 12 — Adversarial peer review

After completing the scientific and manuscript work, conduct an independent simulated review from three perspectives.

Reviewer 1: Mathematical optimization and statistical modelling.

Reviewer 2: Digital image processing, experimental methodology and competing methods.

Reviewer 3: Research novelty, reproducibility and publication quality.

For each reviewer, identify:

- Major strengths.
- Major weaknesses.
- Mathematical concerns.
- Novelty concerns.
- Experimental confounds.
- Unsupported claims.
- Missing comparisons.
- Reproducibility concerns.
- Reasons for rejection.
- Specific corrective actions.

Do not assign an artificially positive acceptance recommendation.

Resolve verifiable critical issues and document unresolved concerns.

Create FINAL_PEER_REVIEW.md and SUBMISSION_READINESS.md.

## 17. Required final deliverables

Produce or update:

1. Complete improved source code.
2. Versioned original implementation.
3. Mathematical verification report.
4. Executable mathematical unit tests.
5. Verified literature review.
6. Novelty comparison matrix.
7. Corruption-generation pipeline with evaluation labels.
8. Fair baseline implementations.
9. Resumable benchmark scripts.
10. Raw per-image experimental results.
11. Statistical analysis scripts.
12. Ablation results.
13. Calibration results.
14. Publication-quality figures.
15. Reproducible experiment configurations.
16. Environment and dependency documentation.
17. Updated README with execution commands.
18. Complete LaTeX manuscript.
19. Compiled research paper PDF.
20. Supplementary material where appropriate.
21. Final independent peer-review report.
22. Submission readiness report.
23. Persistent research progress report.

Use existing repository conventions wherever possible rather than unnecessarily reorganizing the entire project.

## 18. Execution strategy and completion criteria

Execute the phases sequentially according to scientific dependencies.

Prioritize:

P0 — Mathematical correctness, numerical stability, literature novelty and direct validation of clipping versus replacement.

P1 — Fair comparisons, expanded datasets, repeated seeds, statistical analysis and calibration.

P2 — Additional experiments, computational analysis, real-world relevance and manuscript preparation.

Do not stop after producing a plan.

Perform actual repository modifications, execute feasible tests, run experiments and inspect results.

Do not attempt to complete every computationally expensive experiment in a single model response.

When a long-running experiment is necessary, prepare and validate its executable script, launch it only where the environment supports reliable execution, and record the exact command and progress.

Do not repeatedly poll long-running experiments or waste model usage on unchanged files.

At the end of every working session, update RESEARCH_PROGRESS.md with:

- Completed tasks.
- Exact files modified.
- Commands executed.
- Measured results.
- Failed experiments.
- Remaining tasks.
- Blockers.
- Estimated computational requirements.
- Exact next command or action.

Classify every task as:

- VERIFIED.
- IMPLEMENTED BUT UNTESTED.
- RUNNING.
- PENDING.
- FAILED.
- BLOCKED.

Never classify a task as VERIFIED without supporting evidence.

If access, hardware, permissions or usage limits prevent completion, preserve all progress and document the blocker.

Do not falsely declare the research submission-ready.

## 19. Start now

Begin by inspecting the existing repository and the latest three-page SWaD-PnP manuscript.

Preserve the current implementation.

Create the persistent research tracking files.

Verify the existing experimental claims against raw results.

Then begin mathematical verification, numerical stability testing and the literature investigation.

Proceed to the direct clipping-versus-replacement discrimination experiment as the first major scientific validation task.

Work autonomously through feasible tasks without requesting approval for routine non-destructive research changes.

Ask for clarification only when an essential decision, unavailable resource, destructive operation or external cost requires my involvement.

The objective is not to finish quickly or produce a visually impressive paper.

The objective is to produce scientifically defensible research that can withstand critical international peer review.

Optimize for scientific quality, genuine novelty, reproducibility and efficient use of the available Codex allowance.

Begin execution now.
