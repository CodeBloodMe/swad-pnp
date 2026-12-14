# Experiment protocol and replication

The completed experiments isolate the observation model and the estimator's decision. All clean values, corruption probabilities and sample budgets are specified in the scripts. The first panel is exploratory and the follow-ups were selected after inspecting it. No frozen SWaD image results were regenerated.

## Completed panels

| Panel | Design | Primary comparison | Saved output |
|---|---|---|---|
| Structural equivalence | P=20, r=.12, identity observation, three ADC codes. Fix world A, search a .001-spaced intensity grid [.05,.45]. Solve two linear equations for the rates in B. Retain positive weights and total replacement ≤.85 or ≤.10 in the separate mild pair. | Maximum separation found on this grid, code-law discrepancy, optimal four-class error, two-world squared-loss floor. | [Simulation and parameters](simulate.py) · [Raw results](results.json) |
| Context and bit depth | Stress pair, 64 unknown-scene pixels, 2, 3, 16 or 256 codes. Second three-code design adds 32 independent known pixels at each of .05,.50,.95 sharing the channel. | Efficient information with unknown u,e,r. Compare fixed midpoint, MAP hard selection, matched equal-prior posterior mean, wrong 9:1 prior, and projection of the midpoint onto a 95% test-inverted intensity set. | [Per-world risk, harm, KL and Monte Carlo SE](results.json) |
| Arithmetic and speed | 64 intensities including zero and one, 256 codes, read SD .025, photon peaks 5, 20, 100. | Tail probability, mass normalization, tighter truncation, TV from variance-matched Gaussian. | [Timing and error records](results.json) |
| Realistic-bit challenge | P=20, 256 codes, u=e=.04,r=.04. Stress alternatives separated by .01,.03,.06, subject to 0.001≤u,e≤.099, u+e≤.10, .02≤r≤.12. | KL at fixed nuisance versus a feasible nuisance fit, plus product-law lower bound at 64 target pixels. Local SLSQP with specified starting point. Any feasible pair gives a valid lower bound. | [Probe](probe.py) · [Optimized pairs](probe_results.json) |
| Exact marginalized data update | 64 draws, two shared sensor calibrations, one unknown intensity, fixed split center .6, penalty 10. Twenty MM steps from .08 and .85 on the same histogram. | Evaluate the marginalized penalized objective by summing the two full-data likelihoods at every iterate. Cross-check the enumerated bin law with the tail-controlled evaluator. | [Objective traces and histogram](probe_results.json) |
| Frozen likelihood control | Continuous clipped Gaussian SWaD likelihood. Two channels (s,u,e)=(.05,.02,.02) and (.15,.12,.08). Simulate 6,000 independent scalar problems per channel, clean intensity uniform over four anchors of the scene prior, pilot=clip(x+N(0,.1²)). Calibration uses independent observations at known intensities .05,.50,.95. | A single data step with the existing responsibility and latent-target functions. Same pilot, draw and penalty 100 for known calibration, MAP-selected calibration and marginalized calibration. Sensor posterior uses the scene likelihood evaluated at the pilot and 0, 3 or 24 known reference samples. | [Control](gaussian_control.py) · [Paired risks and SE](gaussian_results.json) |
| Equal-budget references | 64 total samples, 0, 8, 16 or 32 reference pixels. Split the reference allowance equally over two levels chosen from .05,.25,.50,.75,.95. Fit by maximizing minimum local efficient information at three scene intensities. Assess once at four other intensities and different rates/read noise. | Selected allocation versus all-scene allocation and a simple fixed dark/bright reference design. Known gain throughout. | [Design search](design_probe.py) · [Fit and holdout grids](design_results.json) |

For the first decision panel, 12,000 independent multinomial histograms per truth and design replace individual i.i.d. pixel draws without changing the experiment. Seed 73104. Known-channel classification errors are exact sums over codes. Risk is intensity squared error in [0,1]. Harm is strict excess squared error over that trial's pilot. The two-world posterior mean is Bayes optimal only for the stated two-point prior and squared loss. Numerical ties of analytically equal laws are assigned to A in hard selection. In the SWaD control a noisy external pilot is available as side information in every arm. It is a device for testing a data step rather than a benchmark for generating a pilot from the corrupted image.

## Reproduce

From the workspace root with the existing project environment:

~~~powershell
.venv/Scripts/python.exe ia_pnp/simulate.py
.venv/Scripts/python.exe ia_pnp/probe.py
.venv/Scripts/python.exe ia_pnp/gaussian_control.py
.venv/Scripts/python.exe ia_pnp/design_probe.py
~~~

The scripts replace only their corresponding JSON results. The first records library versions and CPU information. The scalar sensor and design probes need NumPy and SciPy. The Gaussian control also imports the repository's PyTorch functions from src. Timing is machine-dependent. No data downloads, training, denoiser invocation or frozen outputs are required.

## Prospective decision experiment

1. **Physical parameter set.** Before choosing a favorable dataset, establish ranges for gain, read noise, ADC thresholds, endpoint asymmetry and failure rate from documented raw acquisition or a masked calibration chart. Reserve independent exposures to check model fit and to score reference intensities. Record black level, white level and whether replacement arises before or after digitization. Repeated measurements may establish ground truth offline. At inference expose only one observation and the declared in-frame reference allocation.
2. **Primary estimand.** For fixed pixel budget and bit depth estimate the worst admissible difference in patch radiance for pairs with joint TV below a specified tolerance. Use KL/Hellinger constructions for certified lower bounds and interval/branch-and-bound enclosures for upper bounds. Include gain as nuisance. Report bounds with and without oracle calibration, scene texture and sampling error separately. Freeze one application-relevant intensity tolerance from the physical acquisition before collecting outcomes.
3. **Design controls.** Compare equal-budget no-reference, fixed dark/bright patches, proposed references and independent oracle calibration. Include unknown patch means, mixed texture, correlated hot pixels, skewed replacements and alternative mask mechanisms. Validate at camera level. A pixel bootstrap within one image cannot estimate between-camera variability.
4. **Decision controls if the gap survives.** Evaluate frozen SWaD, known-calibration data update, ordinary model averaging, robust feasible-channel minimax estimate, a constant or fixed dead-zone rule and selective projection with the same pilot. Use independent acquisition groups for tuning and evaluation. Report paired mean loss, worst-group loss, excess harm and magnitude, retention/coverage, actual coverage of the uncertainty sets, runtimes and paired uncertainty intervals. Compare selective methods at equal action rates.
5. **Gate.** Advance to a frozen-DRUNet reconstruction comparison only if the lower and upper bounds resolve an application-relevant ambiguity and the chosen design or rule improves the declared task at equal budget on held-out acquisitions. Absence of that gap, poor set coverage under plausible misspecification, or a tie with a fixed design within precision favors ending the algorithm branch. A pointwise Fisher improvement alone is insufficient.
