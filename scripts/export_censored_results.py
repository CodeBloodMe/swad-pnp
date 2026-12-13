"""Generate manuscript result prose directly from the completed paired grid."""
import sys
from pathlib import Path
from statistics import mean, median

from summarize_censored_benchmark import LABELS, interval, load


def main():
    root = Path(sys.argv[1])
    pairs, photos = load(root / "kodak_raw.csv", 24)
    mixed = ("salt", "uniform", "motion_salt", "motion_uniform")
    clean = ("gaussian", "shot_read", "motion_gaussian")

    def paired(conditions, comparison, metric="psnr"):
        return [mean(float(pairs[i, t]["censored"][metric]) -
                     float(pairs[i, t][comparison][metric]) for t in conditions)
                for i in photos]

    gain = paired(mixed, "road")
    lo, hi = interval(gain)
    abstract = (
        f"Across four impulse conditions the mean PSNR difference versus gated ROAD was "
        f"{mean(gain):+.2f}~dB (95\\% photo-bootstrap interval {lo:+.2f} to {hi:+.2f}~dB)."
    )
    (root / "results_abstract.tex").write_text(abstract + "\n", encoding="ascii")
    effects = ", ".join(f"{mean(paired((t,), 'road')):+.2f}" for t in mixed)
    vs_irls = mean(paired(mixed, "irls"))
    vs_hqs = mean(paired(mixed, "hqs"))
    no_impulse = ", ".join(f"{mean(paired((t,), 'hqs')):+.2f}" for t in clean)
    vs_no_latent = mean(paired(LABELS, "no_latent"))
    vs_no_replacement = mean(paired(mixed, "no_replacement"))
    all_latencies = [pair["censored"]["path_ms"] for pair in pairs.values()]
    road_latencies = [pair["road"]["path_ms"] for pair in pairs.values()]
    gain_ssim = mean(paired(mixed, "road", "ssim"))
    wins = sum(x > 0 for x in gain)
    body = rf"""
\paragraph{{Primary comparison}}
SWaD-PnP changed mean PSNR by {mean(gain):+.2f}\,dB relative to gated ROAD
across the four impulse tasks, with a paired 95\% interval of
{lo:+.2f} to {hi:+.2f}\,dB and a positive mean difference on {wins} of 24 photographs.
We used 10,000 bootstrap resamples with the photograph as the unit of resampling.
Paired differences by impulse task, in Table~\ref{{tab:results}} order, were
{effects}\,dB. The corresponding average SSIM difference was {gain_ssim:+.4f}.
Mean differences versus HQS and IRLS were {vs_hqs:+.2f} and {vs_irls:+.2f}\,dB.

\paragraph{{Attribution and cost}}
The full model changed mean PSNR by {vs_no_latent:+.2f}\,dB across all seven conditions
relative to setting the latent targets equal to the measurements.
Allowing replacement changed mean PSNR by {vs_no_replacement:+.2f}\,dB on the four impulse tasks
relative to using the clipped inlier model alone.
For Gaussian denoising, shot/read denoising and Gaussian motion blur,
differences against HQS were {no_impulse}\,dB, respectively.
Median path times were {median(map(float, all_latencies)):.0f}\,ms for SWaD-PnP
and {median(map(float, road_latencies)):.0f}\,ms for gated ROAD
on an NVIDIA Quadro T1000.
Times include the shared pilot, variant-specific preprocessing, and continuation.
"""
    (root / "results_body.tex").write_text(body, encoding="ascii")


if __name__ == "__main__":
    main()
