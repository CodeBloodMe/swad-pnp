"""Stable endpoint moments for prospective censored-likelihood experiments.

The frozen Kodak benchmark uses swad_pnp.censored. This implementation
returns the signed endpoint correction separately to preserve small offsets.
"""
import math

import torch


def endpoint_statistics(distance: torch.Tensor, sigma: torch.Tensor):
    """Return log clipping probability and mean excess past the boundary.

    Distance is positive on the interior side of the boundary. Both inputs
    may be broadcast. Sigma is a finite positive standard deviation.
    """
    t = distance / sigma
    log_probability = torch.special.log_ndtr(-t)
    # Evaluate the ordinary subtraction only where it is well-conditioned.
    middle = t.clamp(max=5)
    inverse_mills = math.sqrt(2 / math.pi) / torch.special.erfcx(middle / math.sqrt(2))
    middle_excess = inverse_mills - middle
    far = t.clamp(min=5)
    # Laplace's continued fraction for phi(t)/Phi(-t) - t.
    denominator = far
    for order in range(20, 1, -1):
        denominator = far + order / denominator
    excess = torch.where(t >= 5, denominator.reciprocal(), middle_excess)
    return log_probability, sigma * excess


def stable_components(y: torch.Tensor, mu: torch.Tensor, sigma: torch.Tensor):
    """Return inlier log likelihood, latent mean and signed target correction."""
    low, high = y == 0, y == 1
    endpoint = low | high
    log_density = -0.5 * ((y - mu) / sigma).square() - sigma.log() - 0.5 * math.log(2 * math.pi)
    log_tail, excess = endpoint_statistics(torch.where(low, mu, 1 - mu), sigma)
    correction = torch.where(endpoint, torch.where(low, -excess, excess), 0.)
    return torch.where(endpoint, log_tail, log_density), y + correction, correction
