"""Development-only sensitivity of calibration under isolated changes."""
import argparse
import csv
from pathlib import Path
from zipfile import ZipFile

import torch

from run_activation_benchmark import get_image
from run_censored_benchmark import TASKS, configuration
from run_final_evaluation import crop128
from swad_pnp.censored import responsibilities
from swad_pnp.censored_numerics import stable_components
from swad_pnp.degradations import BlurOperator, IdentityOperator, motion_kernel_2d
from swad_pnp.drunet import load_frozen_drunet
from swad_pnp.metrics import compute_psnr
from swad_pnp.simulation import simulate_corruption


VARIANTS = (
    ("reference", 8, .5, .03, .55, 1.80, False),
    ("em_2", 2, .5, .03, .55, 1.80, False),
    ("em_16", 16, .5, .03, .55, 1.80, False),
    ("low_prior_count", 8, .1, .03, .55, 1.80, False),
    ("high_prior_count", 8, 2., .03, .55, 1.80, False),
    ("low_initial_rate", 8, .5, .003, .55, 1.80, False),
    ("high_initial_rate", 8, .5, .10, .55, 1.80, False),
    ("narrow_scale", 8, .5, .03, .80, 1.25, False),
    ("wide_scale", 8, .5, .03, .35, 2.50, False),
    ("raw_pilot_for_calibration", 8, .5, .03, .55, 1.80, True),
)


def fit(y, evidence, mask, n, count, initial):
    rates = y.new_full((2,), initial)
    yy, ev = y[mask], evidence[mask]
    for _ in range(n):
        post = responsibilities(yy, ev, rates)
        rates = (post[1:].sum(1) + count) / (yy.numel() + 3 * count)
    return rates


def experiment(prior, clean, op, c, missing, key):
    y = c.observation
    obs, weights, scale, schedule, _, pilot, mu, a, b = configuration(y, c.observed, op, prior, missing)
    raw = op.forward(y).clamp(0, 1)
    texture = (mu - mu.roll(1, -1)).abs() + (mu - mu.roll(1, -2)).abs()
    top = texture > torch.quantile(texture[obs], .75)
    observed_replacements = float(c.impulse[obs].float().mean())
    for name, n, count, initial, lower, upper, raw_pilot in VARIANTS:
        calibration = raw if raw_pilot else mu
        variance = (a * calibration + b).clamp((lower * scale)**2, (upper * scale)**2)
        std = variance.sqrt()
        log_inlier, _, _ = stable_components(y, calibration, std)
        rates = fit(y, log_inlier, obs, n, count, initial)
        evidence, latent, _ = stable_components(y, mu, std)
        gamma = responsibilities(y, evidence, rates)[0]
        w = weights * (scale / std).square() * gamma
        level = schedule[1]
        rho = .23 * (scale / level)**2
        if isinstance(op, IdentityOperator):
            x = (w * latent + rho * pilot) / (w + rho)
        else:
            x = op.solve_weighted_prox(latent, w, pilot, rho, pilot, cg_iters=3, rtol=1e-7, clip=False)
        z = prior.denoise(x.clamp(0, 1), float(level)).clamp(0, 1)
        error = (variance - c.variance).abs()
        yield dict(key, variant=name, true_replacement_fraction=observed_replacements,
                   estimated_replacement_rate=float(rates.sum()), variance_mae=float(error[obs].mean()),
                   texture_variance_mae=float(error[obs & top].mean()),
                   smooth_variance_mae=float(error[obs & ~top].mean()), one_update_psnr=compute_psnr(z, clean))


@torch.inference_mode()
def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    torch.set_num_threads(1)
    device = torch.device("cpu")
    prior = load_frozen_drunet(device)
    rows = []
    with ZipFile("data/McMaster_official.zip") as archive:
        for image in (1, 5, 10):
            clean = crop128(get_image(archive, image, device))
            for task, blur, read, peak, rate, mode, missing in TASKS:
                if task not in ("shot_read", "salt", "motion_uniform"):
                    continue
                op = BlurOperator(motion_kernel_2d(19, 35), *clean.shape[-2:], device) if blur else IdentityOperator()
                c = simulate_corruption(clean, op, seed=981682 + image, gaussian_sigma=read / 255,
                                        poisson_peak=peak, impulse_rate=rate, impulse_mode=mode, missing_rate=missing)
                rows.extend(experiment(prior, clean, op, c, missing, dict(image=image, task=task, seed=981682 + image)))
    with args.out.open("x", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} calibration-sensitivity measurements")


if __name__ == "__main__":
    main()
