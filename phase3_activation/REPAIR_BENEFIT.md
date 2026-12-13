# Can a noisy photograph tell us whether ROAD repair will help HQS?

The earlier gate recognized planted impulses yet missed some impulse-free cases where repair improved final PSNR. The experimental selector asks whether restoring a ROAD-repaired observation improves prediction of hidden RGB samples. It requires one noisy image, the existing frozen DRUNet and no fitting at inference. This experiment covers fully observed denoising.

## Decision and interpretation

Use the existing four-step HQS schedule and its common first denoised iterate. If the standardized pilot residual has Pearson kurtosis above 5, select repair. Otherwise take the central tile (at most 128 by 128), hold out all three channels at every fourth row and column intersection, and replace each held-out RGB vector with its four axial neighbors' average. Estimate the noise level and run ROAD after masking. Denoise the filled tile and its ROAD-repaired counterpart with identical weights and scalar conditioning. For held-out samples, calculate

$$d_i=(p_{raw,i}-y_i)^2-(p_{repair,i}-y_i)^2.$$

Compute four quadrant means of these differences. Choose repair when their mean exceeds their sample standard deviation divided by two. The quadrant margin is a heuristic for spatial consistency. The fixed center tile can miss localized corruption. The selected target is used for the final three full-image HQS steps.

For fixed latent image and masked context, let the conditional held-out mean be $m_i$. Expanding the squares shows that the expected score equals the clean squared-risk improvement of these two predictors plus $2(p_{repair,i}-p_{raw,i})(m_i-x_i)$. Centered independent measurement noise makes the extra term vanish. Clipping, replacement impulses and spatial dependence may introduce bias. The identity concerns the two masked predictions. Their ranking can differ from the ranking of complete unmasked HQS restorations. Conditioning on the initial full-image gate can also change the distribution of the held-out noise. These distinctions prevent interpreting the score or quadrant margin as an unbiased end-to-end risk estimate or a confidence interval.

Blind noisy-target calibration already appears in Batson and Royer. The proposed contribution to investigate is narrower: use paired masked predictions to choose the data target for the remaining iterations of a mixed-corruption PnP solver. Priority for this particular combination remains unestablished. [Noise2Self, ICML 2019](https://proceedings.mlr.press/v97/batson19a.html)

## McMaster experiment

The experiment replayed 144 development and 90 previously examined validation observations. SHA-256 checks matched both saved continuations for every observation. Two live restorations independently reproduced the selected branch and saved PSNR within 0.001 dB. Perturbing every held-out RGB sample left the masked predictor input identical. The probe incurs two extra tile denoiser calls when triggered. Median incremental time on probed McMaster validation inputs was 101 ms. Existing full-image calls and gate overhead are additional.

Validation PSNR in dB. Each parent photograph receives equal weight within a condition. Five crops and three seeds derive from three parent photographs.

| Condition | Raw HQS | Always repair | Frozen gate | Benefit selector |
|---|---:|---:|---:|---:|
| Gaussian 15 | 34.332 | 33.365 | 34.332 | 34.322 |
| Gaussian 25 | 31.039 | 30.941 | 31.039 | 31.082 |
| Shot + read | 27.764 | 28.478 | 27.764 | 28.004 |
| Shot + read + 1% salt/pepper | 25.096 | 28.655 | 28.655 | 28.655 |
| Shot + read + 10% salt/pepper | 17.504 | 28.414 | 28.414 | 28.414 |
| Shot + read + 10% random impulses | 21.987 | 28.934 | 28.934 | 28.934 |

The equal-condition gain over the frozen gate was 0.0016 dB on development and 0.0455 dB on previously examined validation. A cheaper fallback activating above a ROAD fraction cutoff selected a cutoff of 1.0 on development, reproducing the frozen gate. Its search covered all distinct development fractions and optimized the same equal-task, equal-parent PSNR. For shot/read alone, always repairing still won by 0.475 dB on validation. The McMaster validation observations motivated the hypothesis and cannot provide independent confirmation.

## Transfer to CBSD68

Across 48 fresh draws on eight CBSD68 crops the equal-condition difference was **−0.0303 dB** versus the frozen gate. One image improved on average, two tied and five regressed. The data direction reversed for impulse-free shot/read. Always repairing cost 0.7165 dB on these crops, and the selector activated repair on three of eight. The hypothesis that the selector consistently recovers the advantageous branch across photographs is unsupported. The candidate remains experimental.

| Condition | Raw HQS | Always repair | Frozen gate | Benefit selector |
|---|---:|---:|---:|---:|
| Gaussian 15 | 32.859 | 30.329 | 32.859 | 32.804 |
| Gaussian 25 | 30.254 | 29.087 | 30.254 | 30.199 |
| Shot + read | 28.347 | 27.631 | 28.347 | 28.152 |
| Shot + read + 1% salt/pepper | 28.000 | 27.539 | 27.601 | 27.539 |
| Shot + read + 10% salt/pepper | 24.015 | 26.337 | 26.337 | 26.337 |
| Shot + read + 10% random impulses | 25.490 | 26.661 | 26.476 | 26.661 |

The new draws test transfer to another dataset with a smaller crop and one seed. Dataset content and crop size both changed, so this check cannot isolate the cause. In particular, the probe measures one-step masked prediction whereas the deployment decision affects three unmasked updates. A future experiment could test whether scoring the full continuation on masked inputs improves branch ranking enough to justify its cost.

## Reproduction

From the repository root with the project environment active, set PYTHONPATH to src and HF_HUB_OFFLINE to 1. Output arguments must refer to new files.

```powershell
python scripts/evaluate_repair_benefit.py phase3_activation/scene_disjoint/development_branches.csv dev_replay.csv
python scripts/evaluate_repair_benefit.py phase3_activation/scene_disjoint/validation_branches.csv val_replay.csv
python scripts/summarize_repair_benefit.py
python scripts/check_repair_benefit.py
python scripts/replicate_repair_benefit.py cbsd68_replay.csv
python scripts/restore_repair_benefit.py noisy.png restored.png
```

The summary and live checks read the archived CSVs in phase3_activation. The CBSD68 run uses eight uniformly spaced filenames among 68 local clean images, one seed per image and a central 128-pixel square crop. Both complete continuations are evaluated anew.
