# Matched prior-only falsification check

## Question and control

Could repeated use of the frozen denoiser, with no likelihood-based data update after the shared HQS pilot, explain the apparent SWaD-PnP gains? The prior-only arm uses the same pilot, continuation levels, reconstruction bounds and **four DRUNet calls** as SWaD-PnP. At each of the three later stages it denoises the current image without another data attachment. This is a deliberately strong simple control; it has no tuned parameters.

The [frozen synthetic replay](prior_only_frozen_synthetic.py) regenerated all 432 observations in the four primary impulse conditions: 36 photographs, three seeds and four tasks. Each observation and support SHA-256 matched its archived score file before the new arm was evaluated. The original benchmark and its method code were read only. This panel has development-scene-disjoint membership but includes source cohorts explored earlier in the project.

## Measured synthetic results

| Condition | SWaD-PnP minus prior-only (mean paired PSNR, dB) | Positive observations |
|---|---:|---:|
| Salt-and-pepper denoising | +4.673 | 108 / 108 |
| Uniform replacement denoising | +4.615 | 108 / 108 |
| Masked motion + salt-and-pepper | +1.222 | 108 / 108 |
| Masked motion + uniform | +1.438 | 108 / 108 |
| Four-condition mean | **+2.987** | **432 / 432** |

Mean block PSNR was 20.307 dB for prior-only, 22.085 dB for matched HQS and 23.294 dB for SWaD-PnP. The four-condition contrast was positive on all 36 photograph means, with a descriptive photograph-bootstrap 95% interval of +2.815 to +3.165 dB. This establishes that the synthetic gain cannot be explained by the denoiser continuation alone under the frozen simulation. The saved [per-observation scores](prior_only_frozen_synthetic.json) and [summary](prior_only_frozen_synthetic_summary.json) contain the full audit trail.

## Captured-data reversals

On the previously examined 29 upper-saturated [SIDD-CC RAW](REAL_RAW_VALIDATION.md) blocks, prior-only scored **34.262 dB**, versus 31.232 dB for observed-target continuation and 31.163 dB for SWaD-PnP. The mean block contrast favored prior-only by 3.098 dB over SWaD-PnP, although SWaD-PnP won on 11 of 29 blocks. The RAW format is black-level subtracted and left unclipped; the current method clamps its meaningful negative values and treats them as censored zeros. Four Bayer planes were also replicated to RGB for the frozen denoiser. This is a post hoc diagnostic from only four benchmark instances.

On 87 paired [rendered sRGB](REAL_SRGB_VALIDATION.md) blocks, prior-only scored **35.288 dB**, versus 34.771 dB for observed-target continuation and 34.765 dB for SWaD-PnP. The mean block contrast favored prior-only by 0.523 dB over SWaD-PnP. Here the denoiser receives natural RGB, but rendered endpoints are not labeled sensor clips and the likelihood ignores nonlinear processing and code quantization. The sRGB blocks come from the same underlying captures as the RAW check.

## Decision

The data attachment adds clear value under the specified synthetic corruption process and loses to a simpler prior-only continuation in the captured-data diagnostics. The synthetic result is credible within its stated model; the real-sensor restoration claim is not established. The next journal gate is a representation-correct observation model and an independently defined capture protocol with genuine clipping and replacement labels. Repeating synthetic PSNR tests or comparing only with HQS would not resolve this transfer gap.

Reproduce with the project environment: `python ia_pnp/prior_only_frozen_synthetic.py`, `python ia_pnp/prior_only_control.py srgb`, and `python ia_pnp/prior_only_control.py raw_saturated`. Public SIDD-CC files are required for the captured-data scripts and are not redistributed.
