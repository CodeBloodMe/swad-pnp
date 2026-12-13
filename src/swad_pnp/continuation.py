"""Shared blur continuation with independent denoising and penalty schedules."""
from collections.abc import Iterable

from .censored import responsibilities
from .censored_numerics import stable_components


def continue_blur(
    prior,
    operator,
    pilot,
    observation,
    observed_weight,
    denoiser_levels: Iterable[float],
    penalties: Iterable[float],
    *,
    missing,
    calibration=None,
):
    """Yield iterates under matched display bounds after a common pilot.

    Calibration, when present, holds the fixed noise scale, precision, and
    mixture probabilities. All weighted solves use the same PCG budget.
    """
    z = pilot
    for level, penalty in zip(denoiser_levels, penalties, strict=True):
        if calibration is not None:
            std, precision, rates = calibration
            prediction = operator.forward(z).clamp(0, 1)
            evidence, target, _ = stable_components(observation, prediction, std)
            weights = precision * responsibilities(observation, evidence, rates)[0]
        else:
            target, weights = observation, observed_weight
        if calibration is not None or missing:
            x = operator.solve_weighted_prox(target, weights, z, penalty, z, cg_iters=3,
                                            rtol=1e-7, clip=False)
        else:
            x = operator.solve_quadratic(target, z, penalty)
        z = prior.denoise(x.clamp(0, 1), float(level)).clamp(0, 1)
        yield z
