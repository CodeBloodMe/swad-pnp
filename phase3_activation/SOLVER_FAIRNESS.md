# Matched clipping-policy and PCG development experiment

The existing blur comparison mixed two design choices. Uniform FFT fitting clipped its solution to the display range, while weighted PCG supplied the denoiser with an extended input range. This experiment tests each change in isolation. It uses fresh synthetic draws on five McMaster development photographs. The frozen Kodak benchmark remains a historical comparison.

## Setup

All branches start from the same pilot image, use the same regularization value and denoising level, and receive exactly one additional frozen DRUNet call. The evaluation compares denoiser input clipping to [0,1] and [−0.2,1.2]. Every output is clipped to [0,1] after denoising. The pilot retains the existing initialization and is shared across every branch.

- Under motion blur with Gaussian noise, the uniform FFT solution and the three-iteration mean-weight-preconditioned PCG solution use the same data term. Both solvers return their unrestricted solution for the clipping comparison.
- Under masked motion with salt-and-pepper or uniform replacement, the posterior weights and latent targets are fixed at the pilot. PCG is capped at 1, 3, 5, 10, 20, or 100 steps, with relative tolerance 1e-7. The 100-step result is a high-accuracy numerical reference. The three-step mask-only control uses the identical target with uniform weights over observed samples.
- Relative residual and quadratic objective describe the linear solution before clipping or denoising. PSNR and SSIM describe the output of the shared denoiser. Timing synchronizes the GPU around the solver and prior separately. Peak allocated memory includes resident tensors and the model. Solver timings are descriptive because the variant order is fixed.

This is a one-update mechanistic study. It cannot establish the effect of changing the whole continuation schedule or denoiser conditioning independently. The detailed solver comparisons use the same quadratic when reporting objective gaps.

## Measured results

The complete grid has 30 paired observations and 320 rows. An independent one-image smoke test validated the same branch counts before the full run. [Raw paired records](solver_fairness_development.csv) · [Grouped results](solver_fairness_summary.csv)

| Case | Extended minus display PSNR with matched solver | Three-step PSNR difference versus the numerical reference, extended range |
|---|---:|---:|
| Motion + Gaussian, uniform FFT | +0.020 dB | FFT and uniform three-step PCG agree to displayed precision |
| Masked motion + salt-and-pepper, posterior PCG | −0.080 dB | −0.0105 dB |
| Masked motion + uniform replacement, posterior PCG | −0.071 dB | −0.0054 dB |

Clipping policy had a larger effect than the residual difference between three PCG steps and the tighter reference in this single update. Uniform FFT and PCG agree at matched bounds, with median solver times of 1.49 and 9.98 ms. For masked mixed noise, three weighted PCG steps yielded median relative residuals of 7.19e-4 and 6.19e-4, with median solver times of 17.10 and 13.86 ms. Five steps reduced the residuals to 4.01e-5 and 2.99e-5 with times of 24.34 and 22.41 ms. The five-step PSNR deficits were below 0.001 dB. Peak allocated GPU memory was approximately 244 MiB in the mixed cases. This supports using a three-step budget for development at the measured accuracy and cost.

With the latent target, extended bounds and three-step solver fixed, replacing the posterior precision with a uniform observation mask reduced mean PSNR by 0.747 dB on salt-and-pepper and 0.549 dB on uniform replacement. This isolates the spatial weights for that update. Full-continuation matching of bounds and sensitivity to the denoiser schedule remain open.

## Reproduction

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
$env:HF_HUB_OFFLINE='1'
.\.venv\Scripts\python.exe scripts/run_solver_fairness.py phase3_activation/solver_fairness_smoke_replay.csv --smoke
.\.venv\Scripts\python.exe scripts/run_solver_fairness.py phase3_activation/solver_fairness_development_replay.csv
.\.venv\Scripts\python.exe scripts/summarize_solver_fairness.py phase3_activation/solver_fairness_development_replay.csv phase3_activation/solver_fairness_summary_replay.csv
```
