# Bounded posterior-mean pilot — rejected

## Motivation and objective

The SWaD-PnP endpoint target is the EM conditional mean of a *noise-affected pre-clipping measurement*. It is not the posterior mean of the bounded clean measurement. We tested whether the latter would reduce squared error on the already explored SIDD-CC upper-saturated blocks without adding a learned model or an arbitrary confidence weight.

For each pixel, the pilot defines a truncated Gaussian auxiliary prior on clean measurement \(\mu\in[0,1]\) centered at \(z\), with variance \(\bar s^2/\rho\), matching the scale of the existing split quadratic. The likelihood is the same censored Gaussian plus uniform and endpoint replacements as SWaD-PnP. We calculate \(\mathbb E[\mu\mid y,z]\) by Gauss–Legendre quadrature, then use one identical frozen denoiser call. This is a standard Bayes squared-loss rule under the *declared auxiliary prior*, not a new statistical theorem or a validated image prior.

## Results

On all 29 SIDD-CC blocks with at least 1% recorded upper saturation (only four benchmark instances), the one-step means were:

| Candidate | Bounded data-step PSNR | PSNR after one denoiser | Upper-sample MSE after denoiser |
|---|---:|---:|---:|
| Same-weight observed target | 28.936 | 36.003 | 0.0002144 |
| Existing SWaD EM target | 28.921 | 35.981 | 0.0002264 |
| Bounded posterior mean | 28.857 | 34.261 | 0.0012287 |

All PSNR values are means of block scores in dB. The posterior-mean candidate lost about 1.74 dB to the observed-target control after one prior call. A global 24-node first attempt was underresolved. Locally centered quadrature over \(z\pm8\bar s/\sqrt\rho\) was rerun with 48 and 96 nodes. Across 58 matched candidate rows (bounded step and after-prior), 48 versus 96 nodes differed by 0.00029 dB mean absolute and 0.00478 dB maximum. The reported 96-node result is therefore insensitive to this quadrature refinement at the scale of the performance gap.

## Decision

**Do not integrate this candidate into the SWaD-PnP algorithm or manuscript as a proposed improvement.** It is evaluated on an already explored, four-instance subset, and the auxiliary Gaussian prior is not the DRUNet image prior. Better quadrature did not remove the loss. The run supports the conclusion that changing the estimator of the latent measurement alone does not resolve the captured-RAW mismatch. The remaining scientific gate is a physically correct code-domain observation model and independent data with genuine clipping and identifiable defects.

[96-node rows](bounded_posterior_pilot.json) · [48-node rows](bounded_posterior_pilot_local48.json) · [Initial 24-node diagnostic](bounded_posterior_pilot_global24.json) · [Executable pilot](bounded_posterior_pilot.py)
