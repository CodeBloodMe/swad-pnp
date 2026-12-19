# Paired rendered-sRGB transfer diagnostic

## Protocol

The [SIDD-CC public test release](https://huggingface.co/datasets/MhdMohammadi/SIDD-CC/commit/3fec56eab3961a03fe79e7dc15a61c075375f4ee) contains aligned noisy/reference sRGB blocks from the same 29 benchmark instances used in the RAW diagnostic. We fixed block positions 0, 15 and 31 in each instance, giving 87 color blocks of 256 × 256 pixels. Position 0 was previously explored in RAW; this is a transfer diagnostic on the same captures, not a new independent scene cohort. Source file SHA-256 values are `ec401b6d41109c2be1b02e7345766bf2b9673db791b670184efe963b2d0f01a0` (noisy) and `4b1ab53aa9b8321ec51cde6d0da149d64ae4d3a994bebd09b0a28d12707c90a5` (reference).

The three restoration arms share the HQS pilot, four frozen DRUNet calls, continuation levels and bounds. SWaD-PnP and the observed-target control use the same posterior weighting **rule**. Their weights match at the first continuation step and can diverge at later steps because their image iterates differ. We used the rendered RGB blocks directly; this removes the RAW Bayer-to-replicated-grayscale prior mismatch. Rendering, quantization and camera processing mean that an sRGB endpoint is not a labeled physical sensor clip. No naturally occurring replacement defects are labeled.

## Results

| Mean block PSNR (dB) | Input | HQS | Observed-target control | SWaD-PnP |
|---|---:|---:|---:|---:|
| 87 blocks / 29 instances | 26.270 | 27.887 | 34.771 | 34.765 |

SWaD-PnP minus the observed-target control averaged **−0.0054 dB** with a descriptive 95% benchmark-entry bootstrap interval **[−0.0207, +0.0092] dB**. It won on 24 blocks, lost on 33 and tied on 30. Against matched HQS, its mean gain was +6.878 dB, but the nearly identical observed-target result shows that the conditional target is not responsible for that gain on these sRGB blocks. Bootstrap units are benchmark entries, not independent cameras.

Two simpler continuation controls changed the interpretation further. A [recorded-endpoint mask](endpoint_mask_srgb_summary.json) scored 28.966 dB, below the posterior-weighted arms. A [prior-only path](prior_only_srgb_summary.json) retained the same HQS pilot and four DRUNet calls, but removed the subsequent data attachments; it scored **35.288 dB**, exceeding SWaD-PnP by **0.523 dB** on mean block PSNR. The sRGB gain over HQS therefore cannot be attributed to the proposed likelihood update without a stronger control. This is a diagnostic on previously explored captures, not a newly frozen benchmark.

Only 9 of the fixed blocks from 5 entries have any value at the upper code 255. Their mean paired upper-code MSE change was +0.042 dB in favor of SWaD-PnP, with 6 of 9 blocks positive. This is a small, rendered-code stratum without known sensor-event labels, and it does not overturn the whole-block tie or the negative RAW upper-saturation result. Lower code 0 occurs in 76 blocks; its mean fraction is 6.41%, demonstrating how much the rendering convention changes endpoint semantics.

## Interpretation

The RGB-domain check removes one conspicuous representation mismatch but does not produce a measurable whole-block target advantage, and a matched prior-only path performs better. It cannot establish discrimination between physical clipping and replacement, because the test has neither event labels nor a radiometric reference beyond saturation. The RAW check remains the more direct, though imperfect, sensor diagnostic. The paper should keep both checks separate from its synthetic event-labeled experiment.

## Reproduce

Place the two public `.mat` files in `data/SIDD-CC/` under their original names, then run `python ia_pnp/real_srgb_validation.py` and `python ia_pnp/summarize_real_srgb.py` using the project environment. Saved per-block scores are in `real_srgb_validation.json`; the descriptive summary is in `real_srgb_summary.json`. The dataset files themselves are not redistributed.
