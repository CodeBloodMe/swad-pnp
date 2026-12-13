"""Compare inner ADMM and preconditioned CG on identical weighted quadratics."""
import argparse
import csv
from pathlib import Path
from time import perf_counter

import numpy as np
import torch

from swad_pnp.degradations import BlurOperator, gaussian_kernel_2d, motion_kernel_2d
from swad_pnp.splitting import solve_weighted_split


def matrix_from_kernel(psf, shape):
    h, w = shape
    xx, yy = np.indices((h, w))
    rr = (xx * w + yy).ravel()
    matrix = np.zeros((h*w, h*w))
    for u, v in np.ndindex(psf.shape):
        col = ((xx-u+psf.shape[0]//2) % h)*w + (yy-v+psf.shape[1]//2) % w
        matrix[rr, col.ravel()] += psf[u, v]
    return matrix


def records():
    rng = np.random.default_rng(5132)
    shape = (11, 12)
    gpu = torch.device("cpu")
    cases = {"gaussian": gaussian_kernel_2d(7, 1.4), "asymmetric_motion": motion_kernel_2d(9, 24, 0.8)}
    for name, kernel in cases.items():
        n = int(np.prod(shape))
        matrix = matrix_from_kernel(kernel.numpy(), shape)
        op = BlurOperator(kernel.double(), *shape, gpu)
        for seed_case in range(3):
            truth = 0.3 + rng.random(n) * 0.4
            y = matrix @ truth + rng.normal(0, 0.03, n)
            center = np.clip(truth + rng.normal(0, 0.10, n), 0, 1)
            weights = rng.uniform(0.5, 1.5, n)
            weights[rng.random(n) < 0.3] = 0
            for rho in (0.005, 0.025, 0.1):
                normal = matrix.T @ (weights[:, None] * matrix) + rho * np.eye(n)
                rhs = matrix.T @ (weights * y) + rho * center
                reference = np.linalg.solve(normal, rhs)

                def objective(x):
                    return 0.5 * (np.dot(weights, (matrix @ x - y)**2) + rho * np.sum((x-center)**2))

                def tensor(vector):
                    return torch.tensor(vector, dtype=torch.float64).reshape(1, 1, *shape)

                yt, wt, zt = (tensor(v) for v in (y, weights, center))
                base_obj = objective(reference)
                for method in ("admm", "pcg"):
                    for cap in (1, 3, 5, 10, 20):
                        start = perf_counter()
                        if method == "admm":
                            result = solve_weighted_split(op, yt, wt, zt, rho, max(4*rho, 1.5), zt,
                                                          max_iters=cap, atol=0, rtol=0)
                            output = result.image
                            primal, dual = result.primal_norm, result.dual_norm
                        else:
                            output = op.solve_weighted_prox(yt, wt, zt, rho, zt, cg_iters=cap, rtol=0, clip=False)
                            primal = dual = None
                        elapsed = (perf_counter() - start) * 1000
                        x = output.numpy().ravel()
                        yield dict(kernel=name, synthetic_case=seed_case, rho=rho, method=method, iteration_cap=cap,
                                   objective=objective(x), reference_objective=base_obj,
                                   objective_gap=objective(x)-base_obj,
                                   reference_error_l2=np.linalg.norm(x-reference),
                                   normal_residual_l2=np.linalg.norm(normal @ x - rhs),
                                   primal_l2=primal, dual_l2=dual, elapsed_ms=elapsed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    rows = list(records())
    with args.output.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {len(rows)} fixed-weight solver comparisons.")


if __name__ == "__main__":
    main()
