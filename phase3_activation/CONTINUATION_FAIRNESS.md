# Full-continuation clipping comparison

This experiment tests whether the clipping policy changes the comparison between HQS and SWaD-PnP after a complete restoration. It uses the 30 observations from the one-update study, comprising five McMaster development photographs and two draws per photograph under each of three motion-blur conditions. Each draw is checked against the archived observation and mask hash.

## Protocol

Both methods start from the same HQS pilot and use all three remaining DRUNet calls and conditioning levels. The two policies bound the input to every continuation denoiser call to either [0,1] or [−0.2,1.2]. Both retain the original pilot and output clipping. The fully observed HQS data step uses exact FFT inversion. Masked HQS and all SWaD-PnP data steps use three mean-weight-preconditioned PCG steps at a common relative tolerance of 1e-7, as in the one-update check. SWaD-PnP fixes its fitted noise scales and mixture rates at the pilot and updates the posterior weights and stable latent targets from its current iterate.

The final contrast is SWaD-PnP minus HQS under each shared policy. Two within-method contrasts estimate the effect of changing just the bounds. A mixed-policy contrast applies the bounds used in the earlier comparisons to separate methods on these same development observations. The numerical routine and seeds follow this study's protocol, so the mixed-policy contrast is a control within this study. Uncertainty intervals resample five photograph averages with 10,000 bootstrap draws. These are descriptive development estimates.

The four execution paths rotate through timing order within each corruption condition. Path times account for the common pilot, SWaD-PnP calibration where applicable, and all continuation solves and denoiser calls. Metrics are calculated after synchronization and outside those timings. The run also checks the first-update PSNR against the archive for uniform Gaussian HQS and masked mixed SWaD-PnP under both policies.

## Results

The run completed 120 paths. All 30 regenerated observation hashes matched, and all 60 comparable first-update PSNR values matched exactly in the recorded precision. The GPU was a Quadro T1000 with PyTorch 2.14.1+cu130. [Raw paired records](continuation_fairness_development.csv) · [Summaries and paired intervals](continuation_fairness_summary.csv)

| Condition | SWaD-PnP gain, both [0,1] | SWaD-PnP gain, both [−0.2,1.2] | SWaD-PnP extended vs. HQS display |
|---|---:|---:|---:|
| Motion + Gaussian | +0.069 dB | +0.066 dB | +0.061 dB |
| Masked motion + salt-and-pepper | +1.265 dB | +1.342 dB | +1.089 dB |
| Masked motion + uniform replacements | +1.122 dB | +1.129 dB | +0.946 dB |

Under shared display bounds, paired 95% intervals were +0.020 to +0.129 dB for Gaussian motion blur, +0.485 to +2.693 dB for masked salt-and-pepper, and +0.547 to +2.066 dB for masked uniform replacements. The intervals reflect five development photographs. With both methods using display bounds, mean SSIM gains were +0.0128, +0.0852 and +0.0732, respectively.

Switching SWaD-PnP from display to extended bounds reduced mean PSNR by 0.176 and 0.177 dB in the two masked conditions. The corresponding losses for HQS were 0.253 and 0.184 dB. Thus, under this protocol, giving extended bounds only to SWaD-PnP reduced its measured advantage by approximately 0.18 dB relative to shared display bounds. Individual gains and timing can be inspected by seed. At shared display bounds the median path times were 654, 679 and 664 ms for SWaD-PnP and 610, 653 and 640 ms for HQS in table order.

Use shared [0,1] bounds as the development default for the next schedule check. The larger changes under masked blur motivate keeping the same bounds in all subsequent matched comparisons. The present findings apply to the development set, the common pilot and these three conditions.

## Reproduction

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
$env:HF_HUB_OFFLINE='1'
.\.venv\Scripts\python.exe scripts/run_continuation_fairness.py phase3_activation/solver_fairness_development.csv phase3_activation/continuation_fairness_replay.csv
python scripts/summarize_continuation_fairness.py phase3_activation/continuation_fairness_replay.csv phase3_activation/continuation_fairness_replay_summary.csv
```
