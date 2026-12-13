"""Posterior precision and latent targets for a censored contamination model."""
import math

import torch


def components(y, mu, sigma, *, censor=True):
    """Inlier log likelihood and mean of the latent, pre-clipping sample."""
    log_normalizer = 0.5 * math.log(2 * math.pi)
    log_inlier = -0.5 * ((y - mu) / sigma).square() - sigma.log() - log_normalizer
    if not censor:
        return log_inlier, y
    low, high = y == 0, y == 1
    tail_z = torch.where(low, -mu, mu - 1) / sigma
    log_tail = torch.special.log_ndtr(tail_z)
    mills = (-0.5 * tail_z.square() - log_normalizer - log_tail).exp()
    target = torch.where(low, mu - sigma * mills, torch.where(high, mu + sigma * mills, y))
    return torch.where(low | high, log_tail, log_inlier), target


def responsibilities(y, log_inlier, rates):
    """Posterior over clipped Gaussian, uniform replacement, and endpoint replacement."""
    endpoint = (y == 0) | (y == 1)
    terms = torch.stack([
        log_inlier + (1 - rates[0] - rates[1]).log(),
        torch.where(endpoint, -torch.inf, rates[0].log()),
        torch.where(endpoint, (rates[1] / 2).log(), -torch.inf),
    ])
    return terms.softmax(0)


def fit_contamination(y, mu, sigma, observed):
    """Fit two global rates with fixed pilot and variance, using eight EM steps."""
    log_inlier, _ = components(y, mu, sigma)
    values, evidence = y[observed], log_inlier[observed]
    rates = y.new_tensor([0.03, 0.03])
    for _ in range(8):
        post = responsibilities(values, evidence, rates)
        # Positive pseudocounts keep all three component probabilities defined.
        rates = (post[1:].sum(1) + 0.5) / (values.numel() + 1.5)
    return rates
