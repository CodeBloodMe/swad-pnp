"""Truncated ADMM for a fixed weighted circular-convolution quadratic."""

from dataclasses import dataclass
import math

import torch

from swad_pnp.degradations import BlurOperator


@dataclass
class SplitResult:
    image: torch.Tensor
    measurement: torch.Tensor
    scaled_dual: torch.Tensor
    iterations: int
    primal_norm: float
    dual_norm: float
    converged: bool


def solve_weighted_split(
    operator: BlurOperator,
    target: torch.Tensor,
    weights: torch.Tensor,
    center: torch.Tensor,
    rho: float,
    beta: float,
    x_init: torch.Tensor,
    *,
    max_iters: int = 3,
    measurement_box: bool = False,
    atol: float = 1e-5,
    rtol: float = 1e-3,
) -> SplitResult:
    """Minimize the weighted quadratic, optionally subject to 0 <= Hx <= 1.

    Warm-start x and restart the scaled dual at each call. Residuals use the
    measurement-first block order. Only the measurement update can be projected.
    """
    if not all(math.isfinite(v) and v > 0 for v in (rho, beta)) or max_iters < 1:
        raise ValueError("rho, beta and max_iters must be positive.")
    if not all(math.isfinite(v) and v >= 0 for v in (atol, rtol)):
        raise ValueError("Residual tolerances must be finite and nonnegative.")
    if not torch.isfinite(weights).all() or (weights < 0).any():
        raise ValueError("Weights must be finite and nonnegative.")

    weighted_target = weights * torch.where(weights > 0, target, 0)
    hx = operator.forward(x_init)
    dual = torch.zeros_like(hx)
    converged = False
    absolute = math.sqrt(hx.numel()) * atol

    for iteration in range(1, max_iters + 1):
        measurement = (weighted_target + beta * (hx + dual)) / (weights + beta)
        if measurement_box:
            measurement = measurement.clamp(0, 1)
        image = operator.solve_quadratic(measurement - dual, center, rho / beta)
        prev_hx, hx = hx, operator.forward(image)
        primal_residual = hx - measurement
        dual_residual = beta * (hx - prev_hx)
        dual = dual + primal_residual
        primal_norm, dual_norm, hx_norm, measurement_norm, multiplier_norm = torch.stack([
            torch.linalg.vector_norm(value)
            for value in (primal_residual, dual_residual, hx, measurement, beta * dual)
        ]).tolist()
        converged = (
            primal_norm <= absolute + rtol * max(hx_norm, measurement_norm)
            and dual_norm <= absolute + rtol * multiplier_norm
        )
        if converged:
            break

    return SplitResult(image, measurement, dual, iteration, primal_norm, dual_norm, converged)
