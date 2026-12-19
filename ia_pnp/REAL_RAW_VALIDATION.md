# Real sensor noise check for SWaD-PnP

## Data and question

We used the paired RAW test blocks from [SIDD-CC](https://huggingface.co/datasets/MhdMohammadi/SIDD-CC/blob/main/README.md), a reprocessing of the [original SIDD captures](https://abdokamel.github.io/sidd/). The local noisy and reference arrays have SHA-256 values `ca24988d998f4b555b853f9e3d799deb0072b4a5e11fb10fb590d96f9c88cd74` and `08ba9186edb176af110c7fdd4059c393c8922f013ee3b0a1450343f61c73b4b1`. The published [RAW format description](https://huggingface.co/datasets/MhdMohammadi/SIDD-CC/commit/f98697fe5cb7265fd46a6514e78da0c46e9035e3) says the arrays are black-level subtracted and left unclipped. Values below zero are intentional.

This experiment asks whether the restoration data update transfers to captured noise, and whether its conditional pre-clipping target improves upon an observed-target arm with the same posterior weighting rule. The weights are identical at the first continuation step but can diverge later as the image iterates diverge. It does not test a complete RAW imaging pipeline: each of the four Bayer planes is treated as a separate grayscale image replicated to three channels for the frozen RGB DRUNet. The input is clamped to [0,1] to use the existing SWaD-PnP likelihood; the reference is scored without clamping. All three restoration arms use the same pilot, four denoiser calls and frozen schedule. Block position 0 had already been explored in an earlier one-block run; positions 15 and 31 were added by fixed position before this run's outcomes were inspected. Intervals below are descriptive benchmark-entry bootstrap intervals, not claims of independent scenes or cameras.

## Measured results

| Panel | Blocks / entries | HQS | Same weights, observed target | SWaD-PnP | SWaD minus observed target |
|---|---:|---:|---:|---:|---:|
| Captured noise | 87 / 29 | 43.150 | 43.827 | 43.737 | −0.090 dB; entry interval [−0.192, −0.013] |
| Captured noise + injected 5% endpoint and 10% uniform replacements | 87 / 29 | 13.392 | 13.728 | 13.699 | −0.028 dB; entry interval [−0.039, −0.020] |
| Captured upper saturation ≥1% of a block | 29 / 4 | 30.578 | 31.232 | 31.163 | −0.069 dB; 0 of 29 blocks favor SWaD |

All entries are mean block PSNR in dB. SWaD exceeded HQS by +0.587 dB on captured noise (entry interval [+0.251, +0.880]) and +0.307 dB with injected faults (entry interval [+0.250, +0.368]). In the upper-saturation subset, mean squared error *at observed saturated samples* was 0.000662 for SWaD and 0.000534 for the observed-target control. The average paired block change on that stratum was −0.799 dB. Only four benchmark entries supplied the 29 upper-saturated blocks, so that subset is diagnostic.

The full 928-block input scan found 29 blocks with at least 1% observed values at one, across those four entries. In the fixed 87-block panel, native noisy values below zero occupied 5.99% of pixels on average. The input clamp maps them to endpoint zero. The reference itself has some negative values. These facts make the Gaussian clipping interpretation a mismatch for this particular RAW representation. They offer a possible explanation for the target result, but do not establish its cause. The injected-fault arm adds known replacement events after input clamping; it still lacks naturally occurring labeled replacement defects.

A [one-step mechanism diagnostic](target_mechanism_results.json) used the same pilot, rates, precision and first continuation penalty on all 29 upper-saturated blocks. The mean upper-endpoint inlier posterior was 0.977, and its conditional target exceeded the recorded upper endpoint by 0.034 on average. Against the paired reference, the conditional target's mean blockwise upper-sample MSE change was −5.574 dB before output bounding, −0.394 dB after bounding, and −0.250 dB after one frozen denoiser call, where negative values favor the observed-target control. The failure begins in the data update; bounding reduces it substantially. These are diagnostic block means from four benchmark instances.

An exploratory [endpoint partition](target_partition_summary.json) used the same posterior-weighting rule and enabled only one target correction at a time in the full continuation. Weights can change between arms after the first step. Relative to the observed-target control on those same 29 blocks, the upper-only correction changed whole-block PSNR by −0.032 dB and won on 0 blocks; the lower-only correction changed it by −0.037 dB and won on 9 blocks. The original two-sided target changed it by −0.069 dB. Removing the artificial lower-endpoint correction alone therefore does not explain the upper-saturation failure.

A simple [endpoint-deletion control](endpoint_mask_control_summary.json) used the same pilot, denoiser and schedule but set the quadratic data weight to zero at all recorded zeros and ones. On the same 29 selected blocks it scored 30.719 dB, compared with 31.232 dB for the observed-target mixture-weight arm and 31.163 dB for full SWaD-PnP. Thus the selected RAW result is not explained by endpoint deletion alone; it still does not support the conditional target. This is a post hoc diagnostic on previously explored blocks, not held-out evidence.

A stronger [prior-only continuation](prior_only_raw_saturated_summary.json) kept the same HQS pilot and four frozen denoiser calls but omitted the three subsequent data attachments. It scored **34.262 dB** on those 29 blocks, 3.098 dB above SWaD-PnP in mean block PSNR. It won on 18 blocks and lost on 11. The apparent advantage over HQS therefore does not establish that likelihood-based data attachment is beneficial on this RAW panel. This large reversal is consistent with a model/representation mismatch but does not identify its sole cause.

## Consequence for the paper

The paired real-noise evidence shows improvement over HQS under this preprocessing, but a matched prior-only path is better on the selected saturated blocks. It **does not support a general real-sensor benefit for the likelihood-based data attachment or the conditional pre-clipping target**. The synthetic target-isolation result remains valid for its specified model and corruption settings, but should not be presented as real RAW validation. Any journal claim about captured clipping versus replacement needs an acquisition that preserves the RAW code convention, supplies a radiometrically aligned reference for saturated areas, and identifies actual defect events or reports injected replacements explicitly.

The next useful study is a capture protocol with fixed exposure and RAW black/white codes, dark and flat frames for persistent hot/stuck pixel identification, a short-exposure bracket for saturated radiance, and a registered low-noise scene reference. Freeze the scene set, exposure ratios, defect map rule and evaluation strata before running restoration. Compare SWaD-PnP, HQS, the same-weight observed-target control, and an independent published baseline on the same observations. Report both whole-image and endpoint-stratified errors with the scene as the resampling unit. Until those data exist, retain the real RAW run as a falsification check rather than a headline accuracy result.

## Reproduce

From the workspace root with the pinned environment and frozen DRUNet checkpoint:

```powershell
.venv\Scripts\python.exe ia_pnp\real_raw_validation.py
.venv\Scripts\python.exe ia_pnp\summarize_real_raw.py
.venv\Scripts\python.exe ia_pnp\real_raw_validation.py --inject
.venv\Scripts\python.exe ia_pnp\summarize_real_raw.py --inject
.venv\Scripts\python.exe ia_pnp\scan_sidd_endpoints.py
.venv\Scripts\python.exe ia_pnp\real_raw_saturated.py
.venv\Scripts\python.exe ia_pnp\summarize_saturated.py
.venv\Scripts\python.exe ia_pnp\target_mechanism_diagnostic.py
.venv\Scripts\python.exe ia_pnp\target_partition.py
```

Saved per-block scores, endpoint counts, input hashes and summary statistics are in `real_raw_*json`. The dataset itself is not redistributed by this experiment.

As a regression check, the 29 previously evaluated position-0 blocks reproduced all 87 input, HQS and SWaD-PnP PSNR values exactly (maximum difference 0 dB) in the expanded run.
