# Numerical and computational feasibility

**The finite sensor experiment and a marginalized data step are feasible on the existing CPU.** The model is scalar conditional on the sensor parameters and on the split measurement mean. The main computational issue for images is evaluating and validating the nuisance model over many spatially distinct means. The pilot measured neither end-to-end throughput nor a DRUNet quality change.

## Evaluation of the likelihood

The exact expression is an infinite Poisson mixture of Gaussian interval probabilities. The implementation truncates at the Poisson inverse survival cutoff, evaluates interval differences in log-CDF space using the appropriate tail and expm1, and normalizes the retained count law. If the omitted count probability is τ, the TV error of the renormalized count law is τ. A stochastic kernel cannot increase TV, so the bin-law TV and each absolute bin error are bounded by τ before floating-point error. This bound controls absolute probability, not relative error in exceptionally rare bins. Posterior moments and likelihood ratios require separate tail checks when the observed code has tiny probability. For count first moments, the omitted unnormalized first moment at cutoff K is Pμ Pr(Poisson(Pμ)≥K). Read noise is strictly positive in this implementation. Deterministic thresholding would require a separate zero-read-noise branch.

Timings are one measured CPU pass for 64 radiances × all 256 codes at one read noise, Python 3.12.10, NumPy 2.5.5, SciPy 1.18.1, Windows 11. Times include per-row cutoff calculation and both clipping tails. They exclude fitting, denoising and validation against the tighter reference. The Gaussian approximation matches the analog mean and variance and uses the same bins and clipping.

| Peak counts at unit intensity | Seconds | Maximum omitted probability | Largest absolute difference from tighter cutoff | Median / maximum TV from Gaussian |
|---:|---:|---:|---:|---:|
| 5 | 0.189 | 9.52×10⁻¹⁴ | 9.01×10⁻¹⁴ | .409 / .459 |
| 20 | 0.300 | 9.91×10⁻¹⁴ | 9.22×10⁻¹⁴ | .0386 / .0738 |
| 100 | 0.825 | 9.90×10⁻¹⁴ | 9.02×10⁻¹⁴ | .0145 / .0194 |

The worst normalization residual was 4.45×10⁻¹⁶. A second implementation in the data-step check directly summed 120 counts for a specified setting and agreed within 2×10⁻¹³. The tighter-cutoff comparison shares the same Gaussian interval routine, so it checks truncation sensitivity only. The low-count result is evidence against substituting a Gaussian by matching variance alone. [Parameters, errors and timings](results.json) · [Independent count enumeration](probe.py)

Storing one 64×256 float64 probability table costs 128 KiB. Count moments or derivatives require more tables. Caching the interval kernels by read noise and gain, evaluating only the recorded code per pixel, and batching spatial means could reduce cost. Interpolation error, optimization tolerance, rare-bin relative error and whole-image latency would need measurement before a production claim. Global sensor quadrature over gain, read noise and two replacement rates can grow rapidly. The two-hypothesis experiment establishes feasibility for a small candidate set. The frozen DRUNet weights can be reused if the scientific gate is reached.

## Finite-data checks on the guarantee

At one scalar scene mean the two-sensor penalized marginal objective fell from 228.581 to 147.983 from start .08 and from 260.923 to 147.983 from start .85. Both final means were .329104 to six decimals. All 20 iterations in each trace satisfied the numerical descent check. The finite cutoff covers the largest trial means here with negligible omitted tail. This verifies the count surrogate in the tested example. A full array of blur-coupled means and a nonlinear denoising step would change the optimization problem. [Histogram, starts and full traces](probe_results.json) · [Derivation](THEORETICAL_RESEARCH_NOTES.md)

The direct Gaussian control used the existing stable endpoint moments and posterior responsibilities, the same noisy scalar pilot and the same penalty in every arm. With 24 known reference samples, calibrated, MAP-selected and integrated mean squared losses were close for each sensor. With no references, integration sometimes hurt. Adding sensor uncertainty is technically straightforward. Its empirical value depends on the loss and the sensor. [Measured control](gaussian_results.json) · [Interpretation](FALSIFICATION_REPORT.md)
