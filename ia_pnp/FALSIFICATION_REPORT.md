# Tests against the research hypothesis

**Decision: REVISE.** The strongest counterexamples concern the proposed decision. Perfect knowledge of the observation distribution can leave two clean targets possible, while a constant midpoint can be exactly optimal. Conversely, at eight bits a distinguishable signal may benefit more from additional scene samples than from in-frame calibration. Identifying the corruption and selecting a better intensity correction are separate objectives.

## 1. Can equal laws really require different clean intensities?

Yes in the restricted three-code experiment. At peak 20 and read SD .12 the worlds (x,u,e)=(.25,.35,.25) and (.05,.71332539,.06997742) have code probabilities (.41628029,.37039961,.21332010) in both worlds. Maximum computed difference was 5.56×10⁻¹⁷. The equality follows algebraically. Given code zero, true clipping probability was .0571 versus .1837. Minimum four-cause misclassification probability, even with the world supplied, was .4996 versus .2867. These are complementary findings about ambiguity of the clean target and ambiguity of the cause of a single event.

The squared-loss minimax floor for this two-world restriction is .0100. The constant midpoint .15 attains it. When total replacement was capped at .10, the constructed pair was .250 versus .246 and its corresponding floor only .000004. These are lower bounds exhibited by selected pairs, never upper bounds for the model. The dramatic example needs heavy corruption and a coarse ADC. [Pairs and codewise posterior probabilities](results.json)

## 2. Does uncertainty integration prevent harmful correction?

The following are mean squared losses over equal numbers of trials per world. The plug-in picks the more likely world. The integrated rule takes its matched-prior posterior mean. The selective rule projects a fixed midpoint onto the hull of worlds retained at level .05. For this two-point deterministic target, projection harms the midpoint exactly when it selects the wrong world alone. The 9:1 prior favors A while evaluation remains balanced.

| Measurement design | Fixed midpoint | Plug-in | Integrated | 9:1 prior | Selective |
|---|---:|---:|---:|---:|---:|
| 64 pixels, 2 codes | .01000 | .01181 | .00761 | .01317 | .00998 |
| 64 pixels, 3 codes | .01000 | .02000 | .01000 | .01640 | .01000 |
| 64 pixels, 3 codes + 96 known reference pixels | .01000 | .00267 | .00197 | .00348 | .00404 |
| 64 pixels, 16 codes | .01000 | .00144 | .00110 | .00189 | .00228 |
| 64 pixels, 256 codes | .01000 | .000670 | .000499 | .000937 | .001123 |

Under exact equivalence the naive MAP tie-break has worst-world risk .04. The constant midpoint and both equal-prior uncertainty rules coincide exactly. Under the 16-code experiment, integration worsened squared error relative to the midpoint in 3.65% / 3.53% of draws in worlds A/B. Projection did so in .300% / .275%, but its average loss was over twice the integrated loss. At 256 codes the matched mean still outperformed selection in mean squared loss. A selective rule can reduce the *frequency* of harmful moves while worsening overall recovery. Matched averaging is already the optimal squared-loss two-world Bayes rule. No additional label-entropy weight can improve that objective in expectation. [Per-world risk, uncertainty and harm records](results.json)

## 3. Does a direct SWaD data-step comparison agree?

A separate continuous clipped-Gaussian experiment reused SWaD's posterior precision and conditional endpoint targets. It isolates uncertainty about the sensor from uncertainty about which scene intensity generated the data. Each row reports the paired change in MSE, integrated minus MAP-selected sensor, with one Monte Carlo standard error. Harm is the fraction of samples worsened relative to the common pilot. The calibration-known correction is an oracle for sensor parameters only.

| True channel | Known reference samples | Paired ΔMSE ± SE | Plug-in / integrated harm |
|---|---:|---:|---:|
| Lower noise and replacement | 0 | −.000506 ± .000021 | 22.00% / 22.55% |
| Higher noise and replacement | 0 | +.000152 ± .000026 | 39.13% / 40.22% |
| Lower noise and replacement | 24 | −.0000086 ± .0000035 | 24.88% / 25.55% |
| Higher noise and replacement | 24 | +.0000014 ± .0000021 | 37.82% / 37.82% |

Harm frequency did not improve in either uncalibrated channel. In the high-noise channel integration also increased MSE. Known calibration collapses the integrated quadratic exactly to the frozen data term. With 24 reference pixels, mean posterior probability of the correct sensor exceeded .997 in each channel. A single quadratic correction only minimizes its surrogate. An improved full-image decision does not follow. This control supplies a noisy pilot independently of the measurement, uses identity physics and fixed within-channel variance, and omits the denoiser. [All six paired conditions and comparator losses](gaussian_results.json)

## 4. Is the ambiguity attributable to unknown corruption at eight bits?

Allowing the replacement rates and read noise to vary gives *feasible near-matches* in a 256-code experiment. At x=.98 against .95, one-pixel KL fell from .006280 (fixed nuisance) to .005757. For 64 pixels the resulting two-point MSE lower bound was .0001284. At .50 against .53, KL fell only from .013143 to .012986. At .02 against .05 both KL values exceeded .098. Allowing nuisance changes did relatively little in these examples. Most of the finite-sample difficulty already exists with a known sensor. These local fits neither certify a global minimum nor exclude other, harder pairs. A lower bound that is positive even for the known channel does not by itself demonstrate value from adapting to uncertain corruption. [Nine constrained pairs and all KL values](probe_results.json)

## 5. Do reference pixels justify their cost?

In the stress pair the all-scene three-code efficient information was numerically zero. Adding 96 known reference pixels raised it to 214.5, but increased the budget. A separate mild-corruption search fixed the **total** at 64 samples. At three codes it selected 32 scene samples and 16 each at known .05 and .50. Worst held-out local information was 175.4, against effectively zero with 64 scene samples and 20.0 with a fixed design using 16 dark/bright references. Both reference locations and allocation differ in that comparison. At 256 codes the search selected all 64 scene samples. Worst held-out information was 760.1 versus 595.6 for the fixed-reference control. This is a local design criterion under known gain. Actual finite-sample minimax radiance loss and feasibility of physical in-frame references remain open. [Fit/holdout results](design_results.json)

## What failed and what remains testable

The broad priority claim fails against earlier minimax denoising under channel uncertainty. Scalar known-channel weighting already addresses much label ambiguity. The exact alias collapses much of the apparent adaptive benefit to a constant-estimator result. The data-step guarantee gives descent of a likelihood objective and the selective construction trades error frequency against error magnitude. Neither delivers a general squared-error advantage over SWaD. A narrower question survives: at a real sensor's resolution and nuisance bounds, how much *extra* radiance uncertainty comes from the unknown channel, and which equal-budget observation design can eliminate it? A sharp negative answer would also be a substantive result. [Closest prior work](PRIOR_ART_IDENTIFIABILITY.md) · [Decision and ranked contributions](NOVELTY_FRONTIER.md)
