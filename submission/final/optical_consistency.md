# When can a white pixel be ruled out as an optical highlight?

## Abstract

A recorded white pixel can result from optical saturation or a digital overwrite. We test whether neighboring quantized measurements admit any nonnegative scene capable of generating the observed patch. On 272 injected overwrites superposed on photographic textures, a known Gaussian blur allowed 173 optical explanations to be excluded. Permitting widths from 0.80 to 1.10 pixels reduced this count to 113. For 59 of the lost decisions, another admissible width yielded a feasible scene. A local deconvolution intervention reduced error around candidate sites by 0.80% relative to a directional rule at known width. These results describe the limits of a single-site decision under simulated acquisition.

## Optical consistency

Rhoads detects structure sharper than the point spread function (PSF) with a linear filter. Whyte and colleagues showed how poorly estimated bright sources propagate error into nearby detail. Our question concerns which recorded patches *exclude every optical explanation* when the blur width is uncertain. Quantization intervals, positivity and linear programming are established techniques. Priority for this particular test remains open. [Rhoads](https://arxiv.org/pdf/astro-ph/0002041) · [Whyte et al.](https://www.di.ens.fr/willow/research/saturation/) · [Laska et al.](https://doi.org/10.1016/j.acha.2011.02.002)

Let a nonnegative 9 by 9 radiance patch x generate 25 valid measurements through a normalized 5 by 5 Gaussian kernel A(s). The model permits arbitrarily bright sources. Noise is bounded in absolute value by e. Rounding to step q and clipping to [0,1] give each interior code y an interval [max(0,y−q/2−e), y+q/2+e]. For white the upper limit is infinite. For black the lower limit is zero. Closed edges conservatively allow quantizer ties. Denote these bounds by l and u.

For fixed width s, impose the 24 neighbor intervals and maximize the center prediction. The optical hypothesis fails when the maximum is strictly below the lower limit of white. Equivalently, for nonnegative multipliers p and m on finite upper and lower neighbor constraints, require

    A_neighborsᵀ (p − m) ≥ a_centerᵀ.

Then a_center x ≤ pᵀu − mᵀl follows by multiplication by nonnegative x. Minimize this bound by linear programming. Upper limits alone correspond to m = 0. A saturated neighbor still supplies a lower constraint. The interpretation assumes the surrounding measurements obey the model. An inconsistent neighborhood alone cannot localize a fault to the center.

### Width uncertainty

Write the normalized Gaussian matrix as B(s)/Z(s). Since radiance is nonnegative and unbounded above, z = x/Z(s) spans the same orthant at every width. Each entry of B(s) increases weakly with s. For any interval [a,b] containing the true width, an optical explanation therefore satisfies

    B(a) z ≤ u,    B(b) z ≥ l,    z ≥ 0.

This follows by sandwiching B(s)z between the two endpoints. Excluding this relaxed system excludes every width in the interval. Conversely a feasible scene at one exact width supplies a competing explanation. We bisect inconclusive intervals to depth ten, allowing unresolved outcomes. We minimize a common nonnegative constraint slack, treating values up to 10⁻⁷ as compatible for numerical purposes. The argument uses a common normalization, fixed kernel support and no radiance ceiling. Results are floating-point feasibility checks.

An explicit counterexample illustrates the risk of fixing the wrong width. A point source blurred at width 0.80 produces a center of 1.001 before clipping. At assumed width 0.95 the symmetric horizontal neighbor bound gives 0.824, below the required 0.985. An exact-width test would reject a genuine highlight in this example. The wider model admits the generating width.

## Experiment

We used 24 Kodak photographs for threshold selection and 68 CBSD68 photographs for evaluation. Both collections have prior project exposure. Four grayscale crops per photograph supplied backgrounds scaled to [0.03,0.42]. Each received a simulated point, line, step or plateau. Two versions shared the geometry, texture and noise. We scaled the feature to produce a blurred center in [1.02,1.32] for genuine clipping or [0.55,0.97] for an injected white overwrite. This construction confounds event identity with feature strength and limits generalization. The true width was 0.95 pixels, q = 1/4095 and noise was uniform within ±0.015. We scored only the center, assumed candidate locations known and used an equal number of optical and overwritten cases. The chosen width range is a sensitivity experiment.

The PSF score uses one minus the local Gaussian average. For a white center this has the ordering of a sign-reversed PSF-minus-delta filter with fixed coefficient. We adapted the threshold to the maximum optical score on Kodak. The same convention applies to the four-neighbor Laplacian and to one minus the smaller of the horizontal and vertical pair averages. The comparison covers the linear score from Rhoads, with empirical calibration and a simplified noise law.

To isolate the consequence of deletion, we solved ridge deconvolution on the halo with penalty 0.01 times squared radiance norm. We omitted all other white samples and either retained the candidate as a unit-valued equality or deleted it. We clipped the sharp prediction and reference to [0,1] for scoring. Error covers the unsaturated noncentral sites in the central 5 by 5 square, pooling squared errors within a photograph before averaging photographs. This local proxy measures nearby error, which includes smoothing bias as well as ringing.

## Results

| Decision | Overwrites removed / 272 | Genuine whites removed / 272 | Nearby MSE |
|---|---:|---:|---:|
| Retain center | 0 | 0 | 0.053758 |
| Delete center | 272 | 272 | 0.056561 |
| Delete every true overwrite | 272 | 0 | 0.053277 |
| PSF score | 102 | 4 | 0.052846 |
| Laplacian | 186 | 7 | 0.052808 |
| Directional rule | 138 | 0 | 0.052525 |
| Upper bounds alone | 100 | 0 | 0.052639 |
| Both bounds, known width | 173 | 0 | 0.052103 |
| Both bounds, uncertain width | 113 | 0 | 0.052136 |

At known width the mean error reduction relative to the directional rule was 0.804% with a descriptive paired 95% bootstrap interval of 0.391% to 1.299% over 20,000 photograph resamples. The method improved 30 of 68 photograph means. Selecting the directional threshold retrospectively on evaluation labels would catch 159 overwrites at zero observed false rejections. The matched-width advantage therefore depends partly on calibration. The interval method caught 45 of 68 plateau faults versus five using upper limits alone. For point features it tied the directional detector at 56 of 68.

Of 173 nominal exclusions, 113 survived the width range, 59 admitted a feasible alternative scene at an exact width, and one remained unresolved. The other 99 overwrites were already compatible at nominal width under the numerical test. Thus the observed count of exclusions lies between 113 and 114 for a fully resolved search, conditional on the numerical feasibility decisions. A coarser relaxation gave only 21 exclusions. Treating all of that initial loss as physical ambiguity would substantially overstate the effect.

Deleting every true overwrite yielded higher error than several selective rules. The event label alone cannot specify the best action for this biased solver. A near-white overwritten pixel can still constrain a bright feature better than dropping the sample altogether.

## Scope

The simulation supports a local ambiguity analysis. The small change in reconstruction error and the loss of detections under width uncertainty weaken the case for a new general restoration algorithm. The present experiment uses synthetic optics, bounded noise, a single possible fault and a local ridge solver. Its results do not establish full-image SWaD performance or real-camera accuracy. Independent optical measurements, calibrated noise limits and naturally occurring defects would be needed to extend those claims.

## Reproduction

Run the following from the project root with the local Kodak24 and CBSD68 collections and the project Python environment. The width study regenerates the paired inputs using the original random stream. Its flag arrays follow test-row order in the CSV.

    python scripts/optical_intervals.py
    python scripts/optical_audit.py
    python scripts/optical_width.py

[Paired data](../../phase4_final/optical_intervals.csv) · [Scores](../../phase4_final/optical_intervals.json) · [Bootstrap and counterexample](../../phase4_final/optical_audit.json) · [Width analysis](../../phase4_final/optical_width_refined.json)
