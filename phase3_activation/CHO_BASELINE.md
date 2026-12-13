# Cho et al. released deconvolution baseline

This comparison evaluates the robust EM deconvolution method from *Handling Outliers in Non-Blind Image Deconvolution*, ICCV 2011. It uses the public mirror carrying Sunghyun Cho's MATLAB sources and example images. A portable, signature-verified GNU Octave 10.3.0 runtime supplies the Image package. [Paper DOI](https://doi.org/10.1109/ICCV.2011.6126280) · [Released source and examples](https://github.com/CoupeLibrary/handleoutlier)

## Comparison paths

- **Released solver.** Run the unmodified numerical source. The author example uses the supplied blurred image, normalized PSF, sigma 5/255 and sparse-prior coefficient 0.003. Inspect agreement with the supplied 8-bit reconstruction. On the fully observed development cases use the same released solver and its native boundary extension, coefficient 0.003, and a blind scalar noise estimate from the common project estimator.
- **Periodic-mask extension.** Use the same EM responsibilities, sparse prior, regularization, initialization solve, 15 outer EM iterations and 25-step CG cap. Replace boundary extension with the benchmark's known periodic domain and replace the internal all-observed mask with the supplied observation mask. This isolates support for the benchmark's two acquisition settings. A separate source file is generated from exact textual replacements, while the mirrored source stays intact.

The extension uses the same floating-point observations, PSFs and masks as the frozen full-continuation development comparison. The exporter checks every SHA-256 against the 30 archived observations. It writes the clean image only for the scoring script. Native Cho accepts no observation mask, so its score is recorded only on the 10 fully observed cases. Both Cho paths use the same blind scalar estimate and the released demo regularization coefficient throughout. This coefficient is the starting setting for development comparisons. The paper and released code describe other strengths for other examples. This run does not establish that 0.003 is the best choice for the current corruption regimes.

Use the archived matched [0,1] HQS and SWaD-PnP results for paired quality comparisons. The timing for Cho measures its CPU solver. The archived HQS and SWaD-PnP paths use a GPU, so speed differences also reflect their execution platforms. The test uses the 30 existing McMaster development observations and adds no held-out scores.

## Source provenance

- Mirrored source archive SHA-256: 7fcf7c8b00b83c26dc6217ea227b842dc9acb88bc753518665f92b276b3b7c83.
- Portable runtime archive SHA-256: 4595b055c73de090839f5b86f289b0ac22b69549676b3452252306fffdc37ac6. Detached signature verified using the GNU keyring and John W. Eaton's signing key DBD9C84E39FE1AAE99F04446B05F05B75D36644B. [Official Octave 10.3.0 release](https://octave.org/news/release/2025/10/01/octave-10.3.0-released.html)
- The archived MATLAB sources and examples retain their original notices. The research package can reproduce the compatibility extension by fetching the archive and applying the local exporter.

## Author-example check

With Octave 10.3.0 and Image 2.18.1, the 15-iteration run completed on the supplied 1002 × 661 night-city input in 339.1 seconds on one CPU thread. The computed output scored 25.415 dB PSNR and 0.81585 SSIM against the supplied ground truth. The authors' stored PNG scored 25.521 dB and 0.81614 SSIM with the same evaluator. Comparing the two outputs directly gave 45.74 dB PSNR and mean absolute difference 0.00172 on the unit range. About 94.0% of channel values differed by no more than one 8-bit code. This verifies a close reproduction under Octave, with a 0.106 dB gap to the stored score. [Measured example results](cho_example_scores.json)

## Paired development run with coefficient 0.003

The complete initial grid contains 40 Cho paths. The periodic-mask version uses all 30 verified observations. The released solver uses the 10 fully observed Gaussian-motion cases. The comparator rows are the measured HQS and SWaD-PnP runs with a common [0,1] denoiser input bound. [Per-draw PSNR, SSIM and solver time](cho_development.csv) · [Photograph-paired differences and intervals](cho_development_summary.csv)

| Development condition | Cho path | Cho PSNR | HQS PSNR | SWaD-PnP PSNR |
|---|---|---:|---:|---:|
| Motion + Gaussian | Released | 10.738 | 22.985 | 23.053 |
| Motion + Gaussian | Periodic-mask | 10.576 | 22.985 | 23.053 |
| Masked motion + salt-and-pepper | Periodic-mask | 7.439 | 17.996 | 19.262 |
| Masked motion + uniform replacement | Periodic-mask | 6.953 | 18.792 | 19.914 |

Median solver times were 66.7 seconds for the released Gaussian control and 50.4–53.6 seconds for the three periodic-mask tasks. These timings were recorded with four concurrent single-threaded Octave workers. The very low PSNR also occurred on the released fully observed path. The values establish poor transfer of this parameter preset to these development observations. They should be kept as diagnostic results while investigating hyperparameter sensitivity.

## Regularization and operator check

On development photograph 04, seed 541233, the Octave circular forward projection agreed with the project's projection within a maximum absolute sample difference of 4.77e-7. This rules out a PSF convention mismatch on the checked input. On the same draw for each condition, increasing the periodic-mask regularization from 0.003 produced a large improvement. [Per-setting probe results](cho_strength_probe.csv)

| Condition | Cho at 0.003 | Best tested Cho | Best tested coefficient | SWaD-PnP |
|---|---:|---:|---:|---:|
| Motion + Gaussian | 10.431 | 19.160 | 0.03 | 20.430 |
| Masked motion + salt-and-pepper | 5.862 | 17.217 | 0.10 | 15.649 |
| Masked motion + uniform replacement | 5.522 | 16.991 | 0.10 | 16.283 |

On this single photograph and seed, the strongest tested Cho setting exceeded SWaD-PnP by 1.568 dB and 0.708 dB in the two masked conditions. The same-image selection favors the tuned method on this diagnostic, so this is evidence of a possible ranking reversal and parameter sensitivity. It is insufficient for a general performance conclusion. Calibrate the regularization and inlier-noise scale on development scenes and freeze them before an independent comparison.

## Reproduction

Run from the repository root after fetching the cited archive and expanding its source and night-city example under `literature/cho2011/handleoutlier-master`. The Windows commands assume the verified portable Octave runtime is extracted under `literature/cho2011/runtime/octave-10.3.0-w64`. Create a fresh output and cases directory for a replay. Local third-party files reside outside the tracked research results.

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
$octRoot=(Resolve-Path 'literature/cho2011/runtime/octave-10.3.0-w64').Path
$env:OCTAVE_HOME=Join-Path $octRoot 'mingw64'
$env:PATH="$env:OCTAVE_HOME\bin;$octRoot\usr\bin;$env:PATH"
$env:OPENBLAS_NUM_THREADS='1'
$env:OMP_NUM_THREADS='1'
$octExe=Join-Path $env:OCTAVE_HOME 'bin/octave-cli.exe'
New-Item -ItemType Directory -Path literature/cho2011/results_replay

.\.venv\Scripts\python.exe scripts/export_cho_cases.py phase3_activation/continuation_fairness_development.csv literature/cho2011/handleoutlier-master/code literature/cho2011/cases_replay
& $octExe --quiet --no-history --no-init-file --eval "addpath('scripts'); run_cho_example('literature/cho2011/handleoutlier-master', 'literature/cho2011/results_replay/example.mat');"
.\.venv\Scripts\python.exe scripts/score_cho_baseline.py example literature/cho2011/handleoutlier-master literature/cho2011/results_replay/example.mat phase3_activation/cho_example_replay.json

1..4 | ForEach-Object -ThrottleLimit 4 -Parallel {
  $worker=$_
  $runner=$using:octExe
  & $runner --quiet --no-history --no-init-file --eval "addpath('scripts'); run_cho_development('literature/cho2011/handleoutlier-master', 'literature/cho2011/cases_replay', 'literature/cho2011/results_replay', $worker, 4);"
  if ($LASTEXITCODE) { throw "Worker $worker failed" }
}
.\.venv\Scripts\python.exe scripts/score_cho_baseline.py development literature/cho2011/cases_replay literature/cho2011/results_replay phase3_activation/continuation_fairness_development.csv phase3_activation/cho_replay.csv phase3_activation/cho_replay_summary.csv

New-Item -ItemType Directory -Path literature/cho2011/strength_replay
& $octExe --quiet --no-history --no-init-file --eval "addpath('scripts'); run_cho_strength_probe('literature/cho2011/handleoutlier-master', 'literature/cho2011/cases_replay', 'literature/cho2011/strength_replay', 1, 1);"
.\.venv\Scripts\python.exe scripts/score_cho_baseline.py strength literature/cho2011/cases_replay literature/cho2011/strength_replay phase3_activation/cho_replay.csv phase3_activation/cho_strength_replay.csv
```
