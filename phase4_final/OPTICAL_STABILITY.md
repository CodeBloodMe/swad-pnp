# How stable is the optical ceiling?

**Decision — revise as a theory paper.** The new result is a sharp change of error exponent for a specific rule under two-source observations. It does not establish that the larger window is necessary for every estimator or that it improves camera defect detection.

[Paper](../submission/final/optical_limits.pdf) · [Derivation](../submission/final/optical_stability.tex) · [Experiment plan](STABILITY_PROTOCOL.md) · [Camera results](optical_stability_totals.csv) · [All exposures](optical_stability_camera.csv)

## Claim and limitations

Normalize the true integrated center to one. Lift the neighbors at a valid Gaussian width floor. Let δ be the largest absolute difference between a lifted interval endpoint and a reference two-atom exponential mixture with the same center. Both endpoints must be finite for this precision bound. For point samples from spots of exactly the floor width the reference can be the true lift. For square pixel averages the proof bounds the difference using the interval widths, aperture and blur range. The true center is unknown in use, so the normalized error is an analysis parameter. The implemented rule operates on measured intervals.

The earlier five-neighbor Gram inequality gives exactness on two atoms, but can have large derivatives near a unit correlation. The new argument constructs two reflected linear majorants from secants through the reference atoms. The 5 by 5 rule permits a choice with a power between one and two, uniformly controlling the coefficients at bounded slopes. The 3 by 3 rule trades an ill-conditioned secant against an axial pair. Its sharp worst excess scales as δ to the two-thirds power. The 5 by 5 worst excess scales linearly. Constants depend on the slope bound. These precision claims use valid intervals before reserving the deletion. With one genuinely bad lower reading, the guarantee is protection of compatible centers when the remaining bounds hold. Arbitrary cap failures or multiple invalid lower readings are outside that guarantee.

A separate square of a linear combination of two hyperbolic sines proves that a different 3 by 3 test can attain linear precision using all reliable intervals. This counterexample rules out a universal claim about the information in eight neighbors. It is a theoretical comparator and has no camera performance claim.

A common positive pixel aperture preserves the optical mixture class. For a uniform square and two isotropic generating spots the normalized lift is sandwiched by its two log-tangent exponentials and a multiplicative curvature factor. The proof controls the variance of every tilt of a truncated Gaussian. It treats finite integration and blur mismatch as explicit contributions to δ. It does not assume that a Gaussian fitted to a pixel average is the physical point spread function.

## Novelty audit

- The [earlier priority audit](OPTICAL_EXTERNAL.md) identifies the classical correlation, moment and rank-two results. The optical question concerns a scalar missing-center ceiling and deletion of an unknown lower measurement.
- [Eftekhari, Bendory and Tang](https://arxiv.org/abs/1805.09513) and [Kurmanbek and Robeva](https://arxiv.org/abs/2210.09979) study positive measure recovery and stability from separable measurements. [Liu and Ammari](https://arxiv.org/abs/2212.00536) analyze resolution of positive near-colliding sources in Fourier data. A source localization guarantee or its noise exponent cannot be directly transferred to this missing-center objective.
- [Barreto, Marchal and Arbel](https://arxiv.org/abs/2403.08628) study optimal sub-Gaussian proxies for truncated variables. Our aperture argument needs only a uniform upper bound. Concentration, variance control, the square-certificate principle and the union bound are established tools.
- The strongest priority candidate is the matched two-thirds versus linear rate for the specific one-deletion fragment rule, including the adverse projection family and the bounded secant construction. The targeted literature check did not establish priority. Related results on incomplete positive moment matrices and robust exponential interpolation remain a risk. A pre-existing theorem for this same functional and deletion model would narrow the contribution.

## What was tested

[Deterministic grid](optical_stability_rates.csv) · [Fitted exponents](optical_stability_fit.json) · [Integration](optical_stability_integrated.csv) · [Coverage](optical_stability_noise.csv)

- On 11 lifted perturbations with δ equal to h cubed, the final six log-log points gave exponents 0.66734 and 1.00056. The fits check the construction. The proof supplies the worst-case bounds.
- For 2,048 pairs per setting at width 1.1, unit square integration raised the median 5 by 5 excess from below 1e-12 to 2.49%. When true widths ranged from 1.1 to 1.265, reducing the floor from 1.1 to 0.88 raised the integrated median excess from 7.15% to 33.10%.
- We sampled 8,192 integrated scenes at each of three center levels using Poisson counts, Gaussian read deviation of seven electrons, rounding and saturation. The three nominal 95% simultaneous patch intervals covered 8,170, 8,157 and 8,147 complete patches respectively. Neither window rejected a simulated optical center. The 70,000-electron centers all clipped and most corresponding patches also had clipped neighbors. A finite excess theorem cannot be applied to those unbounded endpoints.
- The aperture simulation checks the analytic envelope, the reflected linear majorants and the implemented ceilings. This uses a two-source generative model. Real sensor exposures below test practical consequences and do not verify the latent two-source model or coverage at an unknown true intensity.

## Camera findings

This analysis reuses the [Andor](OPTICAL_CCD.md) and [LCO](OPTICAL_EXTERNAL.md) panels. It is exploratory. The exposure-specific width proxy was the earlier Andor training fifth percentile or the LCO header-derived standard deviation. The following frame-wide comparison uses 80% of the width after subtracting 1/12 in variance. The frame-wide family spends the error budget over an entire exposure, independently of how the candidates were chosen. The 25-reading budget is only a sensitivity comparison for selected peaks. Nominal 95% protection requires the stated noise and optical assumptions. Registered LCO images, fitted widths, read-noise assumptions and residual calibration errors preclude interpreting it as a verified real-world confidence level.

| Rule | Andor dark-confirmed / 8,108 | LCO labelled / 2,910 | Repeat flags / 22,914 | Unmarked flags / 25,626 | Labelled skips |
|---|---:|---:|---:|---:|---:|
| Upper-only 5 by 5 | 3,498 | 1,733 | 397 | 71 | 0 |
| One deletion 3 by 3 | 3,498 | 1,619 | 213 | 69 | 97 |
| One deletion 5 by 5 | 3,498 | 1,436 | 199 | 69 | 298 |
| Upper fallback | 3,498 | 1,733 | 409 | 71 | 0 |

All four methods flagged all four clipped Andor defect readings and none of the 74 Andor star controls at this setting. The 5 by 5 rule tightened 31 labelled LCO ceilings but gained no labelled detection. Of 298 labelled abstentions, 297 were positive under upper limits alone. Fallback recovered them with 12 more repeat flags. Across all four frame-wide width choices it gained at most one labelled detection. On the less conservative patch budget at the 80% floor, fallback gained two labelled peaks and ten repeat flags. There is no basis for claiming superior detection. A labelled transient can occur at multiple pixels and a repeat-source flag need not be an error. There are 23 exposures, with multiple observations per camera and field.

## Reproduction

After the original Andor and LCO reproduction steps, run from the project root.

~~~powershell
uv run --frozen python scripts/optical_stability_sim.py
uv run --frozen python scripts/optical_stability_camera.py
uv run --frozen python scripts/optical_stability_check.py
~~~

The last command uses the saved tables and Python standard library only. It checks exposure counts, paired changes, skips and slopes, and rebuilds the grouped table. The camera script uses the raw Andor frames and the downloaded LCO FITS products. No camera data are distributed here.

## Next falsification

Test whether linear precision survives a single truly erroneous lower neighbor, with the faulty location unknown. Separate robust protection from accuracy conditional on correct bounds. Compare with the four-corner moment relaxation under identical deletion assumptions. For a new camera study measure the optical width and pixel response separately from the test fields, use bracketed close pairs and dark frames, and estimate frame-level optical rejections before deployment claims.
