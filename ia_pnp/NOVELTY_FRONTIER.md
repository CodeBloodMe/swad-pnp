# IA-PnP novelty decision

**REVISE.** Advance the question of how much clean radiance an uncertain sensor can hide. The present evidence does not support a new uncertainty-weighted PnP algorithm or a new conference submission. Keep the current SWaD release frozen while evaluating the narrower question.

The closest conceptual predecessor is universal minimax denoising under channel uncertainty. The closest pipeline predecessor handles signal-dependent camera noise and quantization by variable splitting. Bayesian PnP with Poisson likelihoods already supports uncertainty quantification. A new paper would need to exploit the restricted physical channel family to establish something quantitatively sharper than these frameworks. [Gemelos et al.](https://web.stanford.edu/~tsachy/pdf_files/Universal%20Minimax%20Discrete%20Denoising%20under%20Channel%20Uncertainty.pdf) · [Chakrabarti and Zickler](https://arxiv.org/abs/1204.2994) · [Klatzer et al.](https://doi.org/10.1137/25M1736062)

## Ranked contributions

### 1. Radiance ambiguity attributable to sensor uncertainty

**Known.** Observational equivalence, two-point minimax bounds and moduli of continuity are established. A code can also have an ambiguous mechanism under a fully known channel. **Gap.** There is no sharp bound here on the radiance error attributable to unknown gain, read noise and replacement once ordinary photon noise is held constant. **Proposed result.** For a declared design D and physical class Θ, bound the maximum |μ−μ′| over pairs with joint Hellinger distance ≤ε. Compute it with nuisance parameters shared between the worlds and with nuisance allowed to vary. The difference quantifies how much widening the channel class enlarges this particular modulus. It is not itself an excess-risk theorem. Pair the lower bound with an attainable upper bound or an estimator attaining its scale.

**Why it matters.** It distinguishes the value of sensor calibration from the irreducible error of observing few photons. **Falsifier.** Across calibrated raw operating ranges, the known- and unknown-channel bounds agree within numerical and sampling uncertainty, or the unknown-channel result follows tightly from an existing arbitrary-channel bound without further physical structure. **Feasibility and remaining work.** Low-dimensional likelihood evaluation and explicit pairs work on CPU. A certified global upper bound across continuous parameters, exposure or gain uncertainty, and a physically supported operating range remain open. At eight bits, the pilot found only modest reductions in KL when nuisance parameters changed. This is the highest-priority question, also if its eventual answer is negative. [Construction](THEORETICAL_RESEARCH_NOTES.md) · [Eight-bit evidence](probe_results.json)

### 2. Which calibration pixels are worth sacrificing scene pixels for?

**Known.** Threshold and exposure design, photon-histogram calibration and Fisher-based design are established. **Gap.** A fixed number of samples creates a real cost for dedicating part of one exposure to known reference levels. **Proposed result.** Determine a range of bit depths, exposures and contamination levels where allocating positive in-frame reference area provably reduces worst-case finite-sample radiance error, and a complementary range where the all-scene design suffices. Compare against direct specialization of unknown-channel minimax theory and fixed reference choices.

**Why it matters.** It changes acquisition or use of existing reference regions and could be valuable even without a new denoiser. **Falsifier.** A fixed dark/bright design matches the optimized design, the apparent advantage disappears under unknown reference intensities or a finite-sample criterion, or operational bit depths always prefer the all-scene design. **Feasibility and remaining work.** A 31-design equal-budget search ran on CPU. Three codes favored references and 256 codes favored the all-scene design on the fit grid. Validate finite-sample loss, separate location from budget effects, include gain uncertainty and account for physical reference availability. [Equal-budget experiment](design_results.json)

### 3. Protecting a reconstruction pilot under channel ambiguity

**Known.** Selective prediction, confidence sets and projection under squared loss are established. **Gap.** A useful rule would preserve identifiable-region performance and control *excess loss over a frozen pilot* under defensible sensor misspecification. **Proposed result.** Construct a simultaneous, tractable set of target means for physically plausible channels. Project the pilot or certify a correction direction. State exactly which conditional or frequentist loss is controlled.

**Why it matters.** Avoiding an occasional severe erroneous correction can matter more than optimizing mean loss for applications with a stated asymmetric cost. **Falsifier.** A fixed pilot, simple dead zone or matched posterior mean gives the same harm/coverage curve at equal average cost, or continuum-model coverage fails. **Feasibility and remaining work.** The finite two-world rule works and has a coverage proof. It often doubled mean squared loss relative to averaging. A defensible image-level uncertainty set, real harm metric and held-out validation remain missing. Lower priority until item 1 shows a material gap. [Derivation](THEORETICAL_RESEARCH_NOTES.md) · [Decision trade-off](FALSIFICATION_REPORT.md)

### 4. Integrating sensor uncertainty in the SWaD data step

**Known.** Conditional moments, Bayesian model averaging, EM, fixed-variance Gaussian quadratics and Poisson count surrogates are established. **Gap.** A fast implementation could support experiments on a small set of shared camera parameters. **Proposed result.** Use the integrated expected inlier precision/target or the count-based update as a matched baseline. **Why it matters.** It separates the effects of evaluating a better likelihood, averaging over the sensor and making a different decision.

**Falsifier.** Fixed calibration matches the integrated step, or integrating over the wrong model worsens loss. Both mechanisms already have evidence here. **Feasibility and remaining work.** A scalar shared-sensor count update decreased the exact penalized objective in two tested trajectories. A direct SWaD Gaussian data-step comparison produced gains and losses across channels. Full-image efficiency and performance require validation only if the earlier gates pass. Standalone novelty verdict for this candidate is **NO-GO**. [Computational report](FEASIBILITY_REPORT.md)

## Decision record

| Question | Current answer |
|---|---|
| Is one reported endpoint sufficient to assign its mechanism? | Generally no. The minimum classification error can be computed when the law and clean mean are known. |
| Is the full observation law always non-identifying? | No. The ideal continuous Gaussian mixture has identifiable population parameters under the specified component shapes. The three-code experiment admits an exact continuum of aliases. |
| Does uncertainty-adaptive reconstruction uniformly improve the existing correction? | No in the tested scalar data step. The higher-noise channel showed higher MSE after integration with no references. |
| Is there a defensible new scientific question? | Yes. The size of *additional*, physically plausible radiance ambiguity and the reference budget needed to reduce it. Priority or practical significance for a publishable result is open. |
| Should the conference paper or frozen algorithm change now? | No. The practical and novelty gate remains open. |

[Primary-source comparison](PRIOR_ART_IDENTIFIABILITY.md) · [Theory](THEORETICAL_RESEARCH_NOTES.md) · [Experiment protocol and commands](IDENTIFIABILITY_EXPERIMENT_PLAN.md) · [Feasibility](FEASIBILITY_REPORT.md) · [Falsification](FALSIFICATION_REPORT.md)
