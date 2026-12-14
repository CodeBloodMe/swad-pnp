# When 64 scene pixels are worth less than 48 scene pixels and a reference

The LOROS ambiguity result now has a finite-sample risk comparison. Under the native 12-bit model at 10 ms, the worst-case absolute electron-exposure MSE of any estimator with 64 scene pixels and unknown calibration is at least **5,979 electrons²**, rounded down. An explicit estimator with 48 scene pixels and 16 reference pixels has worst-case MSE at most **2,287 electrons²** with a known reference yield, or **3,176 electrons²** with a shared yield error bounded by ±0.2%, both rounded up. The estimator and the lower-bound witness share the same total of 64 observed codes. The inequalities are analytical and the values use audited floating-point likelihoods. [Risk data](risk_study.json) · [Probability audit](INDEPENDENT_BOUND_VERIFICATION.md)

## Experiment and estimator

The scalar target x is expected photoelectrons from a flat scene in the interval [0,12000]. A world shares the gain g, bias b, read noise and dark current d across pixels. A pixel records the nearest integer to `b + K/g + Gaussian read noise`, clipped to [0,4095], where K has mean x+0.010d. The calibration class is the Cartesian box spanned by the four measured LOROS fits. The lower witness uses two of those measured fits and therefore also applies to the box. The reference arm assumes that a separate set of pixels can receive a nominal 10,000 photoelectrons in the same exposure, with a common relative error bounded by the declared tolerance. This level is a design condition. The LOROS archive supplies sensor calibration fits and transfer curves, while this particular in-frame scene/reference allocation is a model experiment.

Let B₀ be the midpoint of the bias range and R the nominal reference level. Compute the scene and reference mean codes. Subtract B₀ from each and project the centered reference mean onto [R/g_max,R/g_min]. Divide the centered scene mean by this projected denominator, multiply by R and clip the result into [0,12000]. The estimator needs only the observed means and the declared calibration ranges. The known-sensor estimator uses all 64 scene codes, then inverts the gain and bias and subtracts expected dark charge.

## Lower and upper bounds

For two worlds at separation Δ, integrating the minimum of their densities gives a two-point squared-loss lower bound Δ²(1−TV)/4. The direct native-bin calculation found worlds at **8,192 and 8,351.20 electrons** with joint Hellinger distance about **0.03980** at n=64. The total-variation upper bound √(H²(2−H²)) is **0.05627** to the shown precision. A local search helps find this pair. The value is a valid witness lower bound regardless of how close the pair is to optimal.

For the upper bound write S for the bias-centered scene mean and D for the projected reference denominator. The error before clipping into the feasible target range obeys

```text
|R S / D − x| ≤ g_max ( |S − x/g| + (x/R)|D − R/g| ).
```

Projection contracts the second error because R/g belongs to the denominator interval. For each group, bound the mean-code RMSE by the root of `variance bound / sample count + bias bound²`. The variance bound uses the analog shot and read variance, a maximum half-DN rounding residual and a clipping-tail correction. The bias bound uses the Gaussian-smoothed rounding error and clipping tails, along with the permitted bias, dark-current and reference-yield offsets. Minkowski combines the two group RMSE bounds. The code bounds absolute mean rounding bias via the Fourier series of the rounding residual. If a=exp(−2π²σ_min²), then a/[π(1−a)] dominates the sum of its nonzero harmonics. Clipping of a rounded value is bounded by analog excess beyond the rails shifted inward by half a DN. Gaussian tail moments control each end up to 15,000 electrons, with an explicit shifted Poisson second-moment bound for larger counts. No asymptotic Gaussian approximation to shot noise enters the risk bounds.

| Design | Reference yield uncertainty | Worst-case MSE bound, electrons² |
|---|---:|---:|
| 64 scene, sensor known | — | upper about 197 |
| 64 scene, sensor unknown | — | lower about 5,979 |
| 56 scene + 8 reference | zero | upper about 3,550 |
| 48 scene + 16 reference | zero | upper about 2,287 |
| 48 scene + 16 reference | ±0.2% | upper about 3,176 |
| 48 scene + 16 reference | ±0.5% | upper about 7,288 |

At ±0.5% these bounds overlap. The comparison supplies no conclusion at that tolerance. The crossings in the JSON identify where the proved upper-bound construction stops separating the risks. They are sufficient tolerances under this model and do not identify the optimal allocation or tolerance.

In 12,000 simulations per state and signal, the worst observed state MSE at x=8,192 was 130.4 for the known sensor, 15,402.6 for a nominal scene-only estimator, and 596.6 for the 48+16 ratio estimator with exact reference yield. At x=64 the respective values were 1.38, 2.27 and 1.84. These are simulated operational checks over four fixed states. The scene-only lower bound applies to all estimators, including joint maximum likelihood and Bayesian estimators. [Per-state simulations](risk_study.json) · [Figure](risk_comparison.pdf)

## What this contributes to SWaD-PnP

The experiment bridges the previous Hellinger ambiguity result and a strict comparison against an achievable estimator at the same finite pixel budget. The result concerns **absolute electron exposure** and depends on a traceable reference yield. For white-relative radiance, the earlier data show that conversion gain largely cancels if the reference response is supplied. A second camera, a physically realized or traceably modeled reference and an evaluation with the full restoration algorithm remain necessary to establish the paper's practical scope. [Relative-radiance comparison](white_reference.json)
