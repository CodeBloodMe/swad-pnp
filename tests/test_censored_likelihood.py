"""Checks the boundary moments, mixture semantics and quadratic majorizer."""
import math

import torch

from swad_pnp.censored import components, fit_contamination, responsibilities


def test_endpoint_moments_and_disjoint_replacements():
    y = torch.tensor([0., .25, 1.], dtype=torch.float64)
    mu = torch.tensor([0., .5, 1.], dtype=y.dtype)
    sigma = torch.full_like(y, .12)
    evidence, target = components(y, mu, sigma)
    half_normal = .12 * math.sqrt(2 / math.pi)
    torch.testing.assert_close(evidence[::2], y[::2].new_full((2,), math.log(.5)))
    torch.testing.assert_close(target, y.new_tensor([-half_normal, .25, 1 + half_normal]))
    post = responsibilities(y, evidence, y.new_tensor([.1, .05]))
    torch.testing.assert_close(post.sum(0), torch.ones_like(y))
    assert (post[1, ::2] == 0).all() and post[2, 1] == 0


def test_quadratic_majorizes_negative_log_likelihood():
    rng = torch.Generator().manual_seed(89)
    y = torch.rand(512, generator=rng, dtype=torch.float64)
    y[::3], y[1::3] = 0., 1.
    sigma = .03 + .25 * torch.rand(512, generator=rng, dtype=y.dtype)
    mu = torch.rand(512, generator=rng, dtype=y.dtype)
    candidate = torch.rand(512, generator=rng, dtype=y.dtype)
    rates = fit_contamination(y, mu, sigma, torch.ones_like(y, dtype=torch.bool))
    evidence, target = components(y, mu, sigma)
    post = responsibilities(y, evidence, rates)[0]

    def objective(theta):
        inlier, _ = components(y, theta, sigma)
        endpoint = (y == 0) | (y == 1)
        mix = torch.where(endpoint, rates[1] / 2, rates[0])
        return -torch.logaddexp(inlier + (1 - rates.sum()).log(), mix.log())

    def surrogate(theta):
        return .5 * post * ((theta - target) / sigma).square()

    assert ((objective(candidate) - objective(mu)) <=
            (surrogate(candidate) - surrogate(mu)) + 1e-10).all()
    assert (objective(target.clamp(0, 1)) <= objective(mu) + 1e-10).all()


if __name__ == "__main__":
    test_endpoint_moments_and_disjoint_replacements()
    test_quadratic_majorizes_negative_log_likelihood()
    print("Both censored-likelihood checks passed.")
