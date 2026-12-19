# SWaD-PnP journal readiness

**Decision, 15 December 2026: REVISE.** The [journal manuscript](swad_pnp_journal.pdf) is a complete, compiled research draft, not a scientifically defensible final journal submission. It contains one focused clipping-versus-replacement paper; the separate sensor-reference calibration direction is excluded.

## Verified strengths

- The fixed-parameter censored-mixture data majorizer is derived with its assumptions stated. The manuscript does not claim convergence of the finite-CG, changing-weight, frozen-denoiser continuation.
- The frozen primary benchmark has 36 photographs, three draws and four impulse conditions. All 432 observations were replayed and hash-matched for a new prior-only control. SWaD-PnP won on all 432, with mean paired gain +2.987 dB (descriptive photograph-bootstrap interval +2.815 to +3.165 dB). The original gain over matched HQS was +1.209 dB (interval +0.870 to +1.628 dB).
- A one-step intervention isolates a conditional-target benefit at genuinely clipped measurements under the specified synthetic model. The endpoint posterior does not improve rank discrimination beyond standardized residuals when the prediction and scale are shared.
- The journal PDF compiles to four US Letter pages, with no undefined references or overfull boxes, and all four pages were visually inspected.

## Submission-blocking gaps

1. **Captured-data reversal.** A matched prior-only continuation scores 34.262 dB versus SWaD-PnP 31.163 dB on 29 selected upper-saturated SIDD-CC RAW blocks, and 35.288 versus 34.765 dB on 87 rendered sRGB blocks. An observed-target continuation also leads SWaD-PnP on RAW and ties it on sRGB. RAW preprocessing clamps meaningful negative black-subtracted samples; rendered sRGB endpoints are not physical sensor-event labels. The [falsification report](../../ia_pnp/PRIOR_ONLY_FALSIFICATION.md) gives full details.
2. **No event-labeled capture benchmark.** [SIDD-CC](https://huggingface.co/datasets/MhdMohammadi/SIDD-CC/blob/main/README.md) supplies paired denoising references, not reliable labels distinguishing natural clipped inliers from replacement defects. Its public card also notes that severely black-clipped S6 captures were excluded. A real clipping-and-defect result needs original code values, black/white metadata, radiometrically aligned references through saturation, and independent defect labels or explicitly injected faults.
3. **Incremental method novelty.** [Cho et al.](https://mlanthology.org/iccv/2011/cho2011iccv-handling/) already combine saturation and outliers with EM; [Shu et al.](https://openaccess.thecvf.com/content/WACV2024/papers/Shu_Deep_Plug-and-Play_Nighttime_Non-Blind_Deblurring_With_Saturated_Pixel_Handling_Schemes_WACV_2024_paper.pdf) combine saturated-pixel handling with plug-and-play deblurring. The likelihood identities and target-risk algebra are established tools. The current synthetic isolation is useful evidence but does not by itself establish a major new scientific contribution.
4. **Close comparison incomplete.** The tuned Cho solver was evaluated; a complete verified Shu implementation has not been run on a compatible task. Component-only tests must not be labeled a full Shu comparison.

## Next scientific gate

Specify a code-domain likelihood matching a documented real capture and test it against the observed-target, prior-only, endpoint-mask and close published-method controls on a frozen scene/camera panel. Report genuine clipped, replacement and interior strata separately, with scene-level uncertainty and failure cases. If the full update still loses to prior-only on the real clipped stratum, narrow the paper to a simulation-specific method or pursue a different research question. Formatting, author metadata and venue checks follow only after this gate.

The current source, PDF, scripts and measured JSON results are saved in the workspace. No external submission is claimed.
