# Reference repeatability and transfer to SWaD-PnP

**A stable average white level can hide substantial error in a small reference patch.** The 400-pixel white ROI repeated within 0.066% in the sampled captures from both LOROS cameras. Raw contiguous 16-pixel tiles had about 2.8% RMS error relative to the training ROI mean. An independently fitted two-frame flat-field correction reduced that error to about 0.25%. On held-out image crops, allocating 2 of 64 sites to the reference improved SWaD-PnP under shot and read noise, while allocating 8 or 16 worsened end-to-end error. Simple post-reconstruction gain correction matched or beat incorporating the reference gain into the SWaD-PnP data step in this pilot.

[Validation figure](reference_validation.pdf)

## Captured white-reference frames

Downloaded eight white and eight dark TIFFs spanning two distinct units in the same LOROS instrument, identified as cameras 3 and 6 in the native TIFF metadata. For each unit use frame indices 0 and 16 to set the mean and per-pixel flat response and evaluate frames 8 and 24. Use the archive's 20×20 ROI coordinates and subtract the matching dark at each pixel. The native white exposures were 5.559 ms and 4.960 ms respectively. Both channels are at 550 nm and neither held-out ROI has rail clipping. Compute all overlapping 4×4 tiles in each held-out frame and compare their means to the training-frame ROI mean. Spatial tile errors include illumination variation, sensor nonuniformity and sample noise. Their quantiles describe these captures. The overlapping tiles are not independent camera replicates. [Measured output with archive paths and hashes](measured_reference_results.json) · [LOROS data](https://doi.org/10.5281/zenodo.17493261) · [Acquisition method](https://doi.org/10.1186/s40645-025-00783-7)

| Measured quantity | Camera 3 | Camera 6 |
|---|---:|---:|
| Maximum absolute held-out shift of the 400-pixel mean | 0.0652% | 0.0532% |
| Raw contiguous 16-pixel RMS deviation | 2.877% | 2.838% |
| Contiguous 16-pixel RMS deviation after the two-frame flat-field fit | 0.244% | 0.272% |
| Central 95% of the corrected 16-pixel deviations | −0.427% to +0.491% | −0.548% to +0.500% |

The radiometric certificate for the earlier bound concerns a shared error in **absolute photoelectron yield**. The observed frame shifts are short-session DN repeatability, and the corrected tile deviations include random measurement error. These results do not establish absolute yield accuracy, an all-settings tolerance, or an across-session confidence region. The comparison below uses the observed 400-pixel shift as a sensitivity input. The simulated 10 ms reference is a different acquisition from the raw TIFF exposures.

## Equal-budget risk comparison

All values are electron². The reference yield is nominally 10,000 photoelectrons in the calibrated model. The oracle uses a known sensor. Unknown scene-only lower bounds use a two-world witness and the 8- and 16-reference upper bounds use an explicit ratio estimator. The known-sensor control at each scene count is in the JSON.

| Calibration class | Known sensor, 64 scene upper | Unknown sensor, 64 scene lower | 56/8 upper at measured shift proxy | 48/16 upper at measured shift proxy |
|---|---:|---:|---:|---:|
| Camera 3, four published fits | 196.2 | 5,979.4 | 3,639.4 | 2,387.5 |
| Camera 6, two published 550 nm fits | 196.4 | 1,527.1 | 3,547.3 | 2,314.0 |
| Camera 6, four fits including two 650 nm calibration runs | 196.6 | 17,765.0 | 3,741.0 | 2,447.8 |

The matched-band result for camera 6 is inconclusive even with a nominally exact reference. Including fits taken with another band broadens the uncertainty class and restores bound separation. This tests sensitivity to the uncertainty set. The matched-band and expanded sets should be interpreted separately. The observed repeatability and the choice of calibration class are distinct inputs to this result. [Analytical comparison](../MINIMAX_RISK_ANALYSIS.md) · [All numeric results and controls](measured_reference_results.json)

## Frozen-prior image experiment

Use the first six sorted Kodak photos held out from the expanded SWaD evaluation, converted to grayscale and scored on the same central 64×64 crop for all arms. Simulate native 12-bit LOROS camera 3 codes using the two calibration states from the finite-sample witness. In each 8×8 acquisition block reserve r sites for the separate reference draw and treat those corresponding scene measurements as unavailable. Keep the scored scene identical across arms. The reference codes are pooled once per image to estimate its shared gain. The in-step estimator feeds that gain into the frozen SWaD-PnP posterior-precision and censored-target update. Use one DRUNet pilot and three continuation calls with the same schedule everywhere. The post-reconstruction control starts from the matched nominal SWaD-PnP image and uses the same reference gain to rescale it afterward. The nominal and oracle methods run at each matching scene budget. No real raw scene ground truth enters this experiment. [Mixed-corruption runs](image_results.json) · [Shot/read control](image_read_shot_results.json) · [Paired summary](image_summary.json)

| Noise and allocation | Nominal SWaD-PnP MSE | Reference gain in data step MSE | Post-reconstruction rescaling MSE |
|---|---:|---:|---:|
| Shot/read, all 64 scene | 12,582 | — | — |
| Shot/read, 62 scene + 2 reference | 14,258 | 10,236 | 10,162 |
| Shot/read, 56 scene + 8 reference | 20,296 | 16,321 | 16,237 |
| Shot/read, 48 scene + 16 reference | 34,027 | 30,164 | 30,090 |
| Mixed replacement, all 64 scene | 724,879 | — | — |
| Mixed replacement, 48 scene + 16 reference | 617,199 | 612,886 | 607,740 |

The table uses exact nominal reference yield to isolate measurement noise and scene-pixel cost. At an imposed common yield error of either +0.5% or −0.5% in the shot/read case, the 62+2 in-step estimator still had lower mean MSE than the all-scene nominal arm in this six-photo pilot. With replacements, the matched nominal control accounts for most of the apparent benefit at 48+16. The simple rescaling control has lower mean MSE than the in-step method in the shown cases. Photo-level resampling intervals in the summary describe variability across the six photos with the two tested sensor states fixed. They cannot establish between-camera transfer.

## Real-data check for relative radiance

Used actual camera 3 SCT5 low-reflectance frames as the scene and SCT99 frames as the white reference. Dark and flat calibration come from frames 0 and 16. Define the target by the ratio of exposure-normalized, dark-corrected ROI responses on those independent calibration frames. On frames 8 and 24, select 3,000 random site placements per frame and compare scene-only measurement against allocating 2, 8 or 16 of 64 sites to the companion white captures. Every arm uses the same two-frame flat field. This tests relative-radiance calibration on real codes from the same session at separately recorded exposures.

| Scene/reference pixels | MSE with freshly observed white codes | MSE with premeasured white response at the same scene count |
|---|---:|---:|
| 64/0 | — | 1.92×10⁻⁸ |
| 62/2 | 1.44×10⁻⁷ | 1.98×10⁻⁸ |
| 56/8 | 5.47×10⁻⁸ | 2.27×10⁻⁸ |
| 48/16 | 4.43×10⁻⁸ | 2.74×10⁻⁸ |

The stable premeasured white response and all 64 scene codes gave the lowest error. A small fresh reference added sampling noise in this session. This test uses a flat panel, an independent repeat-based relative target and simulated allocation of real measured codes. [Real relative-radiance results](real_relative_results.json)

## Journal decision

Keep the finite-sample LOROS result as a **conditional acquisition limit** in the single SWaD-PnP paper. The image results support testing small shared reference budgets and retaining a simple rescaling baseline. They give no evidence for a new calibration-aware PnP update. A physical absolute-yield claim needs an independently traceable reference, documented spatial calibration and repeat acquisitions across sessions. The two camera units used here share a lab setup. Independent-lab replication and real raw scene restoration with a defensible target remain open.

## Reproduce

From the repository root, use the project environment. The archive fetcher extracts only the white and dark data and ROI metadata used here. The archive directory is local; the public source and checksums are recorded in the result JSON. The image experiment uses the cached official DRUNet checkpoint.

```powershell
$base = 'ia_pnp/real_calibration'
python "$base/reference_archive.py" 'E_dark_spectralon_validation/(raw_data/SCT99(_dark)?/[36]_550/[36]_550_(0|8|16|24)_(img|drk).tif$|processed_data/SCT99/rois/.*[36]_550_.*raw_data.csv$|README.md$)' --download
python "$base/reference_archive.py" 'E_dark_spectralon_validation/(raw_data/SCT5(_dark)?/3_550/3_550_(0|8|16|24)_(img|drk)[.]tif$)' --download
$dir = "$base/reference_budget"
python "$dir/repeatability.py"
python "$dir/real_relative_check.py"
$env:HF_HUB_OFFLINE = '1'
python "$dir/image_transfer.py" --allocations 1 2 4 8 16
python "$dir/image_transfer.py" --allocations 2 8 16 --bias 0 .005 --clean-channel --output "$dir/image_read_shot_results.json"
python "$dir/summarize_images.py"
python "$dir/plot_validation.py"
```
