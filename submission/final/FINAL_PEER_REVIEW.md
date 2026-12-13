# Simulated peer review

Three technical perspectives were applied to the manuscript, experiment design and saved evidence. These assessments support internal review.

## 1. Mathematical optimization and statistical modelling

**Assessment.** The sample space uses a common measure for continuous values and atoms at 0 and 1. Jensen's inequality yields a tight fixed-parameter quadratic, with endpoint conditional moments verified against independent numerical calculations. The same-prediction rank identity is a particularly useful check on how the posterior should be interpreted.

**Concern.** The Gaussian moment approximation and frozen pilot variances can be inaccurate near bright textures and under severe count noise. Standard deviations, rates and endpoint labels are partly confounded in a single image. The proof covers the data majorizer at fixed parameters. The proposed solver uses approximate CG, a clipped denoiser input and a changing continuation penalty.

**Disposition.** The manuscript states the fixed-parameter assumptions, separates the theorem from end-to-end performance, and reports the rank identity and the conditional-target intervention. The supplement gives the model and solver checks and the pilot sensitivity. Quantization-aware likelihood and estimation consistency remain open.

## 2. Image restoration and experimental methods

**Assessment.** The four-call comparisons isolate the data update under a common denoiser and clipping policy. The tuned periodic-mask Cho path provides an important independent baseline. The separate Cho-PnP adaptation tests Cho's responsibilities with the common prior. Repeated-seed analysis pairs photographs.

**Concern.** Twelve photos per cohort and twelve total in the Cho panel limit generalization. Some scenes occurred in earlier exploratory runs and any pretraining overlap is unknown. The native-size audit has three salt-and-pepper denoising draws. Boundary mismatch is visibly important in the parking-lot probe. A paired high-dynamic-range dataset and a head-to-head comparison with Shu et al. would test a broader saturation claim.

**Disposition.** The manuscript limits claims to the frozen crop protocol and includes all eight conditions, the tuned baseline and individual regressions. The cited Shu paper establishes prior art in adjusted targets and saturation-aware PnP. We found no runnable author implementation for the present protocol. The real example is qualitative and both tested PnP paths exhibit strong directional ringing. The paper makes no quantitative real-image claim. [Shu et al., WACV 2024](https://doi.org/10.1109/WACV57701.2024.00156) · [Real-example metadata](../../phase4_final/real_qualitative/parking_lot.json)

The pooled matched HQS contrast is +1.21 dB across the four standard impulse conditions. The tuned Cho comparison is +0.12 dB with a 95% interval of −0.57 to +0.95 dB. On masked salt-and-pepper blur, tuned Cho leads by 0.07 dB. The results support a gain attributable to the new data step under the shared prior. They leave comparative advantage against the tuned independent solver unresolved across these masked tasks. [Frozen estimates](expanded_inference.json) · [Per-condition intervals](expanded_pairwise.csv)

## 3. Novelty, reproducibility and publication

**Assessment.** The contribution is specific and inspectable. A bounded-imaging likelihood lets clipped inliers and replacement impulses compete at the same recorded endpoints, then uses both the posterior precision and conditional latent target in a frozen-denoiser reconstruction. The matched intervention measures a consequence of the target correction. Censored mixtures, EM, adjusted saturation targets and PnP each have established precedents.

**Concern.** A limited literature search cannot establish priority over every joint mixture formulation. A local change in clipped-measurement error can have little effect on full-image restoration. The data and checkpoint versions need to remain identifiable. The initial-review template and author portal are separate from the scientific package.

**Disposition.** The paper makes a formulation-and-validation contribution without a first-ever claim. The release includes raw rows, source and input hashes, frozen settings, mathematical fixtures, derivations and build files. The readiness memo records the limits of external reproduction and the venue handoff.

**Overall assessment.** Suitable for author review as a focused conference study. The major review risks are the limited number of test scenes in the strongest comparison, approximation and calibration errors, and the lack of controlled real saturation. A broader superiority claim would warrant rejection on the evidence available here.
