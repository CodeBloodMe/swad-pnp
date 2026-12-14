# How much ambiguity comes from sensor calibration?

**Measured reference follow-up.** Two LOROS units show the difference between a stable white ROI and small-patch spatial error. Six held-out image crops also compare the reference-based SWaD-PnP correction against matched nominal and post-reconstruction rescaling controls. [Repeatability and transfer report](reference_budget/README.md)

**Follow-up.** The [finite-sample risk analysis](MINIMAX_RISK_ANALYSIS.md) compares unknown calibration, known calibration and a 48-scene/16-reference estimator at the same 64-pixel budget. See also the [independent audit](INDEPENDENT_BOUND_VERIFICATION.md), the [asymptotic analysis](FUNDAMENTAL_LIMITS_THEORY.md) and the [replication screen](CALIBRATION_PRIOR_ART.md).

We used four photon-transfer and dark-transfer fits for LOROS camera 3 at 550 nm. The camera operated at 12 bits. The 10- and 8-bit cases group adjacent native codes. Each comparison holds the 10 ms exposure, flat-patch signal and sample budget fixed. The four measured fits span 4.706–4.797 electrons/DN, bias 5.205–5.218 DN, read-noise estimates 0.982–1.004 DN and dark current 6.658–7.127 electrons/s. The [manifest](data/manifest.json) identifies each downloaded member and its checksum. [Stabbins and Kameda calibration paper](https://doi.org/10.1186/s40645-025-00783-7) · [Final Zenodo data, CC BY 4.0](https://doi.org/10.5281/zenodo.17493261)

## Measured calibration states

Each interval encloses the largest change from the stated signal for which the joint squared Hellinger distance is at most 0.1. The known-sensor case maximizes over the same calibration states while requiring each pair of worlds to share a state. The unknown-sensor case allows the two states to differ. The extra ambiguity is the difference between these two radii. Units are expected signal electrons per pixel.

| Depth | Signal | Known sensor | Unknown sensor | Extra |
|---|---:|---:|---:|---:|
| 12 bit | 64 | 1.070–1.078 | 2.320–2.328 | 1.242–1.258 |
| 12 bit | 1,024 | 3.711–3.719 | 23.594–23.609 | 19.875–19.898 |
| 12 bit | 8,192 | 10.398–10.406 | 169.320–169.328 | 158.914–158.930 |
| 10 bit | 8,192 | 10.422–10.438 | 169.336–169.359 | 158.898–158.938 |
| 8 bit | 8,192 | 10.703–10.719 | 169.625–169.641 | 158.906–158.938 |

All rows use 64 independent flat-patch pixels. At 8,192 electrons the extra ambiguity is about 1.94% of the signal. With one pixel at native depth the corresponding extra is about 160 electrons, while the known-sensor radius increases to about 83.4 electrons. Allowing continuous combinations within the measured marginal ranges gives a wider bound of 148.82–159.17 extra electrons at 8,192 electrons and 12 bits. The full output includes lower signal levels and finer numerical checks. [Measured-state bounds](bounds.json) · [Continuous calibration bounds](box_bounds.json) · [Validation](validation.json)

## Radiance relative to a white standard

The electron-exposure target uses an absolute electron scale. For radiance relative to the measured FGS99L10 white standard, the conversion gain enters both the scene and reference response and cancels from the mean DN per unit relative radiance. Using the published reference slope, calibration added up to 0.0931% of target radiance at the dimmest setting and up to 0.000060% at the brightest. Allowing the published slope and two interleaved refits of the same transfer curve added about 0.386% at the brightest setting. This is sensitivity to a small set of response fits from a single calibration curve. [Relative-radiance bounds and fit details](white_reference.json)

## Bound construction and scope

The model rounds and clips a Poisson electron count divided by the conversion gain, plus measured bias and Gaussian read noise. The count includes 10 ms of dark current. Analog read variance is estimated by subtracting the nominal quantization variance of 1/12 DN² from the published dark variance. Hellinger affinity multiplies across independent pixels. Feasible numerical witnesses give lower bounds. For a fixed channel, data processing bounds movement within a radiance interval by the analytic Poisson Hellinger distance. The triangle inequality then excludes intervals, with stochastic monotonicity excluding the far tails of the search. The continuous calibration calculation uses stochastic envelopes from the parameter extremes. Cauchy–Schwarz bounds affinity by the square root of the product of two expectations with reciprocal monotone weights. This yields upper bounds across each gain cell without assuming equal gains can be searched on a finite grid.

These are model-based ambiguity bounds for a single camera and a flat patch below saturation, conditional on the chosen calibration class. The spread across four fits is an empirical sensitivity range. The measured curves check the mean–variance relationship. Fixed pattern, impulse and replacement rates, scene texture, and saturation beyond the working range would require separate data and modeling. The refinements checked likelihoods with an independent direct CDF sum and compared the bounds at narrower search intervals.

## Reproduce

Run from this directory with Python 3.12, NumPy and SciPy. The committed CSVs are sufficient for an offline run. The optional fetch script retrieves those source tables using HTTP ranges.

```text
python bounds.py
python box_bounds.py
python white_reference.py
python validate.py
```
