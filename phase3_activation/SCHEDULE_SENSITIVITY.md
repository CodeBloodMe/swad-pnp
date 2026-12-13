# Independent testing of denoiser and penalty schedules

The full-continuation comparison holds the denoiser input to [0,1]. This follow-up keeps that bound, the common pilot, the fitted SWaD-PnP scale and mixture rates, and the same data solvers. It changes two factors independently during the three continuation steps:

- **Denoiser conditioning.** The original three DRUNet noise levels and a flat sequence set to their geometric mean.
- **Data-step penalty.** The original three values of rho and a flat sequence set to their geometric mean. The penalty sequence is formed from the original levels before the two factors are crossed.

Both factors are tested for HQS and SWaD-PnP on the same 30 McMaster development draws. All paths use four denoiser calls including the pilot. The experiment regenerates every observation and checks its archived checksum. The original schedules are reused from the archived full-continuation study, except for one measured anchor per method and condition to verify the implementation. The experiment records PSNR at each step and SSIM at the final step. It computes paired intervals by resampling photographs after aggregating their two draws.

The selection criterion was recorded before scoring the flat controls. A common replacement schedule qualifies if it improves the mean final PSNR by at least 0.05 dB over the original schedule, equally weighted across both methods and all three tasks, with no method-condition mean loss greater than 0.05 dB. The highest qualifying gain is selected, favoring fewer changes on ties. Otherwise the original schedules are retained. [Recorded protocol](schedule_development_protocol.json) · [Protocol and input hashes](schedule_protocol_sha256.txt)

## Results and decision

The grid contains 240 paths, including 180 new factor tests, six verified annealed anchors and 54 archived annealed controls. All 30 regenerated observation hashes matched. Each anchor reproduced all three PSNR values and the final SSIM within the declared absolute tolerance of 1e-4. [Raw results](schedule_sensitivity_development.csv) · [Paired effects and intervals by step](schedule_sensitivity_summary.csv)

| Change from original schedules | Mean final PSNR difference across six cells | Worst cell |
|---|---:|---:|
| Flat denoiser levels only | −0.137 dB | −0.225 dB |
| Flat data-step penalties only | −0.015 dB | −0.043 dB |
| Both flat | −0.166 dB | −0.232 dB |

For SWaD-PnP, flattening only the denoiser levels cost 0.208 dB in masked motion with salt-and-pepper replacements and 0.192 dB with uniform replacements. Corresponding costs of flattening only the penalty were 0.019 and 0.010 dB. HQS had a small positive mean change of 0.031 dB when only the penalty was flattened in the masked salt-and-pepper condition, with a paired interval of −0.068 to +0.161 dB.

The recorded rule selected the original annealed noise levels and penalties for both methods. The blur freeze records the shared display bounds, four-call budget, three-step PCG cap, code hashes and checkpoint hash. Its scope is the known-motion blur protocol. [Blur schedule freeze](blur_schedule_freeze.json)

## Reproduction

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
$env:HF_HUB_OFFLINE='1'
.\.venv\Scripts\python.exe scripts/run_schedule_sensitivity.py phase3_activation/continuation_fairness_development.csv phase3_activation/schedule_sensitivity_replay.csv
python scripts/summarize_schedule_sensitivity.py phase3_activation/schedule_sensitivity_replay.csv phase3_activation/schedule_development_protocol.json phase3_activation/schedule_sensitivity_replay_summary.csv phase3_activation/blur_schedule_freeze_replay.json
```
