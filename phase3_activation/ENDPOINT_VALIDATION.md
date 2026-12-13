# Direct validation of clipping and replacement

The experiment asks whether the estimated class probabilities are calibrated and whether the conditional pre-clipping target helps reconstruct genuinely clipped observations. It uses the existing corruption simulator and frozen DRUNet. The new label adapter assigns exactly one of missing, ordinary inlier, clipped inlier, endpoint replacement, or uniform replacement. Replacement overrides latent clipping. Missingness overrides both. Labels, pre-clipping measurements and true variances are available only to the evaluation.

## Design

Five McMaster parent photographs and two corruption draws per condition supply the development split. The evaluation uses all 24 Kodak photographs, center crops of 256 by 256, and three fresh draws per condition. These photographs were used in the earlier restoration benchmark. The current experiment uses fresh corruption seeds and new, prespecified endpoints. It tests five conditions, including shot plus read without planted impulses, shot/read with salt-and-pepper or uniform replacements, and two known motion-blur settings with missing observations and replacements.

The design freezes the estimated variance map, mixture rates, and reference at the common first HQS pilot for the discrimination measurements. The comparisons are raw posterior, standardized residual, smooth IRLS, ROAD, gated ROAD, and clipped-inlier-only. Posterior log odds are used for exact ranking to avoid probability saturation. The posterior and the residual both use the same pilot and scale. The dev-only residual probability model is a monotone logistic fit on a histogram of the standardized residual. A grid over development probabilities selects the threshold maximizing pooled F1, separately on exact endpoints and all observed entries. ROAD uses its published project configuration and the gated variant adds the frozen kurtosis rule. The clipped-inlier-only variant predicts zero replacement probability. The fixed development configuration is copied to the evaluation directory.

For the causal comparison, two continuations share the same reference, weights, quadratic solver, regularization parameter, denoiser checkpoint and denoising level. One uses the observed targets and the other uses the conditional latent targets. The latter uses the numerically stable endpoint implementation. Both receive just one additional data step and denoiser call. Errors are logged before and after that call, separating the underlying measurement space from the latent image space. Component-specific masks apply in measurement coordinates, including under blur. The pre-clipping target error is a distinct comparison against the actual noisy draw before clipping, restricted to genuine clipped samples.

Per-photo classification summaries use tie-aware ROC AUC and noninterpolated average precision. Single-class draws have undefined ranking metrics. The raw confusion counts support retention, false rejection and false acceptance calculations. At endpoints, the observed negatives are predominantly genuine clipped measurements. The probability calibration curves pool counts to show absolute frequencies and are descriptive. The paired uncertainty intervals resample photographs after aggregating repeated draws. A positive reconstruction difference is a reduction of MSE, expressed as 10 log10(raw-target MSE / latent-target MSE). Per-condition intervals are descriptive and are unadjusted for multiple comparisons.

## Results

The paired grid contains **360 observations**, **4,320 classification rows**, and **10,800 reconstruction rows**. Source image and observation hashes are checked during the experiment and replay. [Paired summary](endpoint_kodak/summary.csv) · [Classification records](endpoint_kodak/classification.csv) · [Reconstruction records](endpoint_kodak/restoration.csv) · [Observation provenance](endpoint_kodak/provenance.csv)

| Observation condition | Clipped-measurement gain after the denoiser, dB [95% interval] | Whole-image gain after the denoiser, dB |
|---|---:|---:|
| Shot/read | 2.04 [1.57, 2.55] | 0.577 |
| Shot/read + salt-and-pepper | 2.06 [1.58, 2.55] | 0.539 |
| Shot/read + uniform replacement | 1.67 [1.31, 2.05] | 0.617 |
| Masked motion + salt-and-pepper | 0.89 [0.67, 1.12] | 0.025 |
| Masked motion + uniform replacement | 1.18 [0.95, 1.44] | 0.045 |

The latent target was itself closer to the realized pre-clipping measurement on the genuine clipping stratum. MSE ratios expressed in dB favored the latent target by 3.11–3.28 dB across the five conditions. After the single matched denoiser call, the condition means also improved at ordinary inlier and replacement locations. The matched comparison supports an effect of the target correction in this update. The small whole-image changes under blur bound the practical impact of this one-step result.

For salt-and-pepper denoising, endpoint AUROC was 0.8995 for both the posterior and the standardized residual and 0.7516 for ROAD. For masked motion with salt-and-pepper it was 0.9355 for both shared-prediction scores and 0.7906 for ROAD. Equality holds within photo and draw, to the precision reported. Pooled curves can differ because per-image mixture rates shift the posterior scores. The plot uses binned pooling across the two salt-and-pepper conditions. The uniform-only tasks produced just one float32 endpoint replacement each, so their endpoint AUROCs are uninformative. The raw data preserve those counts.

Endpoint Brier score was 0.1236 for the posterior and 0.1424 for the calibrated residual in salt-and-pepper denoising. The paired difference was −0.01879 [−0.02206, −0.01471]. Under masked motion it was 0.0919 versus 0.1050, with difference −0.01307 [−0.02127, +0.00131]. At the respective development F1 thresholds, the posterior caught 89.1% of masked-motion endpoint replacements and retained 68.0% of negatives. The calibrated residual caught 84.9% and retained 94.3%. These percentages pool the measured confusion counts and illustrate the operating-point trade-off. Thresholds were common across evaluation conditions. [Endpoint ROC, precision–recall and reliability](endpoint_kodak/endpoint_curves.png)

The denoising example panel shows the salt-and-pepper draw with the smallest absolute clipped-pixel MSE reduction, Kodak 04 at seed 923531. The correction still reduced clipped-pixel MSE there. The actual regression panel shows Kodak 12 with masked motion and salt-and-pepper, seed 910429, where image MSE increased from 0.025604 to 0.025684, about −0.014 dB. This is the greatest absolute increase in whole-image MSE among the 360 observations. [Denoising example](endpoint_kodak/least_improved_salt.png) · [Blur regression](endpoint_kodak/failure_example.png)

## Reproduction

From the project root with the environment and dataset used in the frozen Kodak benchmark:

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
$env:HF_HUB_OFFLINE='1'
.\.venv\Scripts\python.exe tests/test_corruption_truth.py
.\.venv\Scripts\python.exe scripts/run_endpoint_validation.py development phase3_activation/endpoint_development_replay
.\.venv\Scripts\python.exe scripts/run_endpoint_validation.py kodak phase3_activation/endpoint_kodak_replay --calibration phase3_activation/endpoint_development_replay/calibration.json
.\.venv\Scripts\python.exe scripts/summarize_endpoint_validation.py phase3_activation/endpoint_kodak_replay
.\.venv\Scripts\python.exe scripts/replay_endpoint_case.py phase3_activation/endpoint_kodak_replay 12 motion_salt 910429
.\.venv\Scripts\python.exe scripts/plot_endpoint_validation.py phase3_activation/endpoint_kodak_replay
```

The protocol hashes and development calibration are in [endpoint_development](endpoint_development). The raw experiment records are in [endpoint_kodak](endpoint_kodak).
