"""Periodic, mask-aware Cho et al. ICCV 2011 solver with the released IRLS settings."""
import math

import torch

def first(x, dim, direction=1):
    return x.roll(-direction, dim) - x


def second(x, dim):
    return 2 * x - x.roll(1, dim) - x.roll(-1, dim)


def mixed(x, direction):
    return -first(first(x, -1, direction), -2, direction)


def solve_quadratic(y, z, op, data_weight, regularization, gradient_weights=None):
    rhs = op.adjoint(data_weight * y)

    def apply(x):
        dx, dy = first(x, -1), first(x, -2)
        if gradient_weights is None:
            regularizer = first(dx, -1, -1) + first(dy, -2, -1)
        else:
            wx, wy, wxx, wyy, wxy = gradient_weights
            regularizer = (first(wx * dx, -1, -1) + first(wy * dy, -2, -1)
                           + second(wxx * second(x, -1), -1) + second(wyy * second(x, -2), -2)
                           + mixed(wxy * mixed(x, -1), 1))
        return op.adjoint(data_weight * op.forward(x)) + regularization * regularizer

    result = z
    residual = rhs - apply(result)
    direction = residual
    old_sq = residual.square().sum()
    for _ in range(25):
        if float(old_sq) < 1e-8:
            break
        transformed = apply(direction)
        step = old_sq / (direction * transformed).sum().clamp_min(torch.finfo(y.dtype).tiny)
        result = result + step * direction
        residual = residual - step * transformed
        new_sq = residual.square().sum()
        direction = residual + (new_sq / old_sq) * direction
        old_sq = new_sq
    return result


def cho_periodic(y, observed, operator, sigma, regularization):
    """Run the released Gaussian/uniform EM and sparse-prior solve on a fixed domain."""
    weight = observed.expand_as(y).to(y.dtype)
    z = solve_quadratic(y, y, operator, weight, regularization)
    log_odds_offset = math.log(9 / (math.sqrt(2 * math.pi) * sigma))
    for _ in range(15):
        prediction = operator.forward(z)
        posterior = (log_odds_offset - .5 * ((prediction - y) / sigma).square()).sigmoid()
        w = weight * posterior * ((prediction >= 0) & (prediction <= 1))
        gradients = (first(z, -1), first(z, -2), second(z, -1), second(z, -2), mixed(z, -1))
        reg_weights = [scale * g.abs().clamp_min(.01).pow(-1.2)
                       for g, scale in zip(gradients, (.1, .1, .025, .025, .025), strict=True)]
        z = solve_quadratic(y, z, operator, w, regularization, reg_weights)
    return z.clamp(0, 1)
