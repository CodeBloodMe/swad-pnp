"""Independent checks for the censored model beyond the original smoke tests."""
import argparse
import json
import math
from pathlib import Path

import numpy as np
from scipy.integrate import quad
from scipy.special import ndtr
import torch

from swad_pnp.censored import components, fit_contamination, responsibilities
from swad_pnp.censored_numerics import stable_components
from swad_pnp.degradations import BlurOperator, IdentityOperator


def check_distribution():
    rates = (.11, .07)
    inlier_rate = 1 - sum(rates)
    worst = 0.
    for mu in (0., .27, .81, 1.):
        for sigma in (.01, .07, .35):
            def gaussian(y):
                log_g, _ = components(torch.tensor(y, dtype=torch.float64),
                                      torch.tensor(mu, dtype=torch.float64),
                                      torch.tensor(sigma, dtype=torch.float64))
                return math.exp(float(log_g))

            total = (inlier_rate * (quad(gaussian, 0, 1, epsabs=1e-11)[0]
                                    + gaussian(0) + gaussian(1)) + sum(rates))
            worst = max(worst, abs(total - 1))
    assert worst < 1e-10

    # Round-to-nearest quantization. Uniform impulses also round to endpoints.
    bins = 255
    edges = (np.arange(bins) + .5) / bins
    boundaries = np.r_[0., edges, 1.]
    mu, sigma = .03, .02
    q_inlier = np.diff(np.r_[0., ndtr((edges - mu) / sigma), 1.])
    q_uniform = np.diff(boundaries)
    q_endpoint = np.zeros(bins + 1)
    q_endpoint[[0, -1]] = .5
    q = inlier_rate * q_inlier + rates[0] * q_uniform + rates[1] * q_endpoint
    continuous_zero = inlier_rate * ndtr(-mu / sigma) + rates[1] / 2
    assert abs(q.sum() - 1) < 1e-14 and q[0] > continuous_zero
    return dict(max_normalization_error=worst, quantized_zero_mass=float(q[0]),
                continuous_zero_mass=float(continuous_zero))


def quadrature_excess(t):
    """Scaled integration on the positive excess beyond a clipped boundary."""
    scale = max(1., t)
    density = lambda u: math.exp(-(t / scale) * u - .5 * (u / scale)**2)
    normalizer = quad(density, 0, np.inf, epsabs=1e-13)[0]
    first = quad(lambda u: u * density(u), 0, np.inf, epsabs=1e-13)[0] / normalizer
    second = quad(lambda u: u*u * density(u), 0, np.inf, epsabs=1e-13)[0] / normalizer
    return first / scale, (second - first**2) / scale**2


def check_tail(device):
    ratios = [0., .25, 2., 4.999, 5., 5.001, 8., 16., 32., 64., 128., 231., 1e4, 1e6]
    ref = [quadrature_excess(t) for t in ratios]
    rows = []
    for dtype in (torch.float32, torch.float64):
        mu = torch.full((len(ratios),), .5, dtype=dtype, device=device)
        sigma = .5 / mu.new_tensor(ratios).clamp(min=1e-8)
        sigma[0] = .1
        mu[0] = 0.
        y = torch.zeros_like(mu)
        logp, target, offset = stable_components(y, mu, sigma)
        _, frozen = components(y, mu, sigma)
        _, upper, upper_offset = stable_components(1 - y, 1 - mu, sigma)
        truth = sigma * sigma.new_tensor([m for m, _ in ref])
        stable_error = ((-offset - truth) / truth).abs()
        frozen_error = ((-frozen - truth) / truth).abs()
        assert torch.isfinite(logp).all() and torch.isfinite(target).all()
        assert (offset < 0).all() and (upper_offset > 0).all()
        torch.testing.assert_close(-offset, upper_offset)
        torch.testing.assert_close(upper, 1 - target)
        assert stable_error.max() < (2e-5 if dtype == torch.float32 else 1e-9)
        rows.extend(dict(dtype=str(dtype), t=t, stable_relative_error=float(stable_error[i]),
                         frozen_relative_error=float(frozen_error[i]) if frozen_error[i].isfinite() else None,
                         frozen_nonfinite=bool(not frozen[i].isfinite()),
                         frozen_wrong_sign=bool(frozen[i] >= 0),
                         reference_standardized_variance=ref[i][1]) for i, t in enumerate(ratios))
    return rows


def check_tangency_and_rates():
    y = torch.tensor([0., 1., .14, .65, .87, .0, 1.], dtype=torch.float64)
    mu = torch.tensor([.3, .91, .19, .51, .41, .02, .49], dtype=y.dtype)
    sigma = y.new_tensor([.1, .07, .16, .09, .08, .02, .11])
    max_error = 0.
    endpoint = (y == 0) | (y == 1)
    evidence, target, _ = stable_components(y, mu, sigma)
    for pair in ((0., 0.), (1e-12, 1e-12), (.14, .07), (.4, .599999)):
        rates = y.new_tensor(pair)
        p = responsibilities(y, evidence, rates)
        assert torch.isfinite(p).all()
        torch.testing.assert_close(p.sum(0), torch.ones_like(y))
        replacement = torch.where(endpoint, rates[1] / 2, rates[0])

        def objective(pred):
            logp, _, _ = stable_components(y, pred, sigma)
            return -torch.logaddexp(logp + (1 - rates.sum()).log(), replacement.log())

        step = 1e-6
        gradient = (objective(mu + step) - objective(mu - step)) / (2 * step)
        surrogate_gradient = p[0] * (mu - target) / sigma.square()
        max_error = max(max_error, float((gradient - surrogate_gradient).abs().max()))
    assert max_error < 1e-7
    observed = torch.tensor([True, False, True, True, False, True, False])
    fit = fit_contamination(y, mu, sigma, observed)
    masked = fit_contamination(torch.where(observed, y, torch.nan), mu, sigma, observed)
    torch.testing.assert_close(fit, masked, rtol=0, atol=0)
    torch.testing.assert_close(fit_contamination(y, mu, sigma, observed & False), y.new_full((2,), 1/3))
    fitted = y.new_tensor([.03, .03])
    likelihoods = []
    for iteration in range(9):
        weights = torch.cat(((1 - fitted.sum()).reshape(1), fitted))
        mix = torch.where(endpoint, weights[2] / 2, weights[1])
        obj = torch.logaddexp(evidence + weights[0].log(), mix.log())[observed].sum()
        likelihoods.append(float(obj + .5 * weights.log().sum()))
        if iteration < 8:
            counts = responsibilities(y, evidence, fitted)[:, observed].sum(1)
            fitted = (counts[1:] + .5) / (int(observed.sum()) + 1.5)
    assert np.diff(likelihoods).min() >= -1e-13
    torch.testing.assert_close(fit, fitted)
    return dict(max_gradient_error=max_error, em_penalized_log_likelihood=likelihoods)


def check_three_step_descent():
    # Posterior precisions and targets define a new test fixture. The existing
    # operator suite separately covers generic dense and asymmetric FFT tests.
    rng = torch.Generator().manual_seed(281)
    n = 36
    ref = torch.rand((1, 1, 6, 6), generator=rng, dtype=torch.float64)
    y = torch.rand(ref.shape, generator=rng, dtype=ref.dtype)
    y[..., ::2, ::2] = 0
    y[..., 1::2, 1::2] = 1
    observed = torch.rand(ref.shape, generator=rng) > .25
    rho = .4
    results = {}
    for op in (IdentityOperator(), BlurOperator(ref.new_tensor([[.2, .3, .5]]), 6, 6, ref.device)):
        mu = op.forward(ref)
        sigma = (.005 + .025 * mu).sqrt()
        l, t, _ = stable_components(y, mu, sigma)
        rates = y.new_tensor([.12, .08])
        w = responsibilities(y, l, rates)[0] * observed / sigma.square()
        if isinstance(op, IdentityOperator):
            # The frozen benchmark uses this formula in its identity step.
            x = (w * t + rho * ref) / (w + rho)
        else:
            x = op.solve_weighted_prox(t, w, ref, rho, ref, cg_iters=3, clip=False)
        basis = torch.eye(n, dtype=ref.dtype).reshape(n, 1, 6, 6)
        matrix = op.forward(basis).reshape(n, n).T
        normal = matrix.T @ (w.reshape(n, 1) * matrix) + rho * torch.eye(n, dtype=ref.dtype)
        rhs = matrix.T @ (w * t).flatten() + rho * ref.flatten()
        dense = torch.linalg.solve(normal, rhs).reshape_as(ref)
        objective = lambda a: .5 * (w * (op.forward(a) - t).square()).sum() + .5 * rho * (a - ref).square().sum()
        assert objective(dense) <= objective(x) + 1e-12 and objective(x) < objective(ref)
        residual = (normal @ x.flatten() - rhs).norm() / rhs.norm()
        exact_residual = (normal @ dense.flatten() - rhs).norm() / rhs.norm()
        results[type(op).__name__] = dict(before=float(objective(ref)), after=float(objective(x)),
                                         exact=float(objective(dense)), relative_residual=float(residual),
                                         exact_relative_residual=float(exact_residual))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    devices = ["cpu"] + (["cuda"] if torch.cuda.is_available() else [])
    result = dict(torch=torch.__version__, distribution=check_distribution(),
                  tangency=check_tangency_and_rates(), quadratic=check_three_step_descent(),
                  tail={device: check_tail(device) for device in devices})
    with args.output.open("x", encoding="utf-8") as file:
        json.dump(result, file, indent=2, allow_nan=False)
    print(f"Mathematical verification checks passed. Tail stability verified on {', '.join(devices)}.")


if __name__ == "__main__":
    main()
