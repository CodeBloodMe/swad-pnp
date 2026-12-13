"""Synthetic numerical regression checks. Run without a checkpoint or dataset."""
import itertools
import unittest

import numpy as np
import torch

from swad_pnp.degradations import BlurOperator, IdentityOperator, MaskedBlurOperator, gaussian_kernel_2d, motion_kernel_2d
from swad_pnp.estimator import detect_impulse_outliers, estimate_poisson_gaussian_noise, pearson_kurtosis
from swad_pnp.simulation import simulate_corruption
from swad_pnp.solvers import PnPConfig, run_pnp_solver
from swad_pnp.splitting import solve_weighted_split


def circular_matrix(kernel, shape):
    matrix = np.zeros((np.prod(shape), np.prod(shape)))
    for i, j in np.ndindex(shape):
        for u, v in np.ndindex(kernel.shape):
            row = (i - u + kernel.shape[0] // 2) % shape[0]
            col = (j - v + kernel.shape[1] // 2) % shape[1]
            matrix[i * shape[1] + j, row * shape[1] + col] += kernel[u, v]
    return matrix


def box_reference(matrix, rhs):
    """Enumerate active sets for a small strictly convex box problem."""
    best_cost = float("inf")
    best = None
    for state in itertools.product((-1, 0, 1), repeat=rhs.size):
        state = np.array(state)
        free = state == -1
        x = np.maximum(state, 0).astype(float)
        x[free] = np.linalg.solve(matrix[np.ix_(free, free)], rhs[free] - matrix[free] @ x)
        if ((x < 0) | (x > 1)).any():
            continue
        cost = 0.5 * x @ matrix @ x - rhs @ x
        if cost < best_cost:
            best, best_cost = x, cost
    return best


def tensor(value, shape):
    return torch.as_tensor(value, dtype=torch.float64).reshape(1, 1, *shape)


class RecordingPrior:
    def __init__(self):
        self.calls = []

    def denoise(self, image, sigma):
        self.calls.append((image.clone(), torch.as_tensor(sigma).clone()))
        return image


class MathematicalTests(unittest.TestCase):
    def test_fft_and_adjoint_match_dense_spatial_operators(self):
        rng = np.random.default_rng(26)
        random_psf = rng.random((4, 3))
        kernels = [np.ones((1, 1)), gaussian_kernel_2d(5, 1.1).numpy(),
                   motion_kernel_2d(7, 31, 0.8).numpy(), random_psf / random_psf.sum()]
        for kernel in kernels:
            for shape in [(7, 8), (8, 9)]:
                with self.subTest(kernel_shape=kernel.shape, image_shape=shape):
                    op = BlurOperator(torch.tensor(kernel, dtype=torch.float64), *shape, torch.device("cpu"))
                    matrix = circular_matrix(kernel, shape)
                    a, b = rng.random((2, np.prod(shape)))
                    x, y = tensor(a, shape), tensor(b, shape)
                    np.testing.assert_allclose(op.forward(x).numpy().ravel(), matrix @ a, atol=1e-12)
                    np.testing.assert_allclose(op.adjoint(y).numpy().ravel(), matrix.T @ b, atol=1e-12)
                    torch.testing.assert_close((op.forward(x) * y).sum(), (x * op.adjoint(y)).sum())
                    mask = (x > 0.35).double()
                    masked = MaskedBlurOperator(op, mask)
                    torch.testing.assert_close((masked.forward(x) * y).sum(), (x * masked.adjoint(y)).sum())
                    self.assertAlmostEqual(float(op.forward(torch.ones_like(x)).mean()), float(kernel.sum(dtype=np.float64)))
                    rho = 0.025
                    reference = np.linalg.solve(matrix.T @ matrix + rho * np.eye(a.size), matrix.T @ b + rho * a)
                    np.testing.assert_allclose(op.solve_quadratic(y, x, rho).numpy().ravel(), reference, atol=1e-12)
                    np.testing.assert_allclose(op.solve_uniform_prox(y, x, rho).numpy().ravel(), reference.clip(0, 1), atol=1e-12)

    def test_admm_and_cg_match_weighted_dense_reference(self):
        shape = (5, 6)
        kernel = np.array([[0.05, 0.05, 0.05], [0.1, 0.55, 0.2]])
        matrix = circular_matrix(kernel, shape)
        rng = np.random.default_rng(117)
        y, z, w = rng.random((3, np.prod(shape)))
        w[w < 0.25] = 0
        rho = 0.17
        op = BlurOperator(torch.tensor(kernel), *shape, torch.device("cpu"))
        center, weight = tensor(z, shape), tensor(w, shape)
        target = tensor(np.where(w > 0, y, np.nan), shape)
        reference = np.linalg.solve(matrix.T @ (w[:, None] * matrix) + rho * np.eye(y.size),
                                    matrix.T @ (w * y) + rho * z)
        split = solve_weighted_split(op, target, weight, center, rho, 0.8, center, max_iters=500,
                                     atol=1e-11, rtol=1e-10)
        self.assertTrue(split.converged)
        np.testing.assert_allclose(split.image.numpy().ravel(), reference, atol=1e-8)
        cg = op.solve_weighted_prox(target, weight, center, rho, center, cg_iters=100, rtol=1e-11, clip=False)
        np.testing.assert_allclose(cg.numpy().ravel(), reference, atol=1e-9)
        truncated = solve_weighted_split(op, target, weight, center, rho, 0.8, center, max_iters=1,
                                         atol=0, rtol=0)
        self.assertFalse(truncated.converged)
        self.assertEqual(truncated.iterations, 1)
        hx = op.forward(truncated.image)
        self.assertAlmostEqual(truncated.primal_norm, float((hx - truncated.measurement).norm()))
        self.assertAlmostEqual(truncated.dual_norm, float((0.8 * (hx - op.forward(center))).norm()))
        empty = torch.zeros_like(weight)
        torch.testing.assert_close(solve_weighted_split(op, target, empty, center, rho, 0.8, center).image, center)

    def test_measurement_box_matches_independent_active_set_reference(self):
        shape = (2, 2)
        kernel = np.array([[0.2, 0.8]])
        matrix = circular_matrix(kernel, shape)
        inverse = np.linalg.inv(matrix)
        y, z, weights = np.array([0.2, 0.7, 0.4, 0.3]), np.array([-2.0, 2.7, 0.7, 0.3]), np.array([0.0, 0.8, 0.4, 0.2])
        rho = 0.7
        measurement = box_reference(np.diag(weights) + rho * inverse.T @ inverse,
                                    weights * y + rho * inverse.T @ z)
        self.assertTrue(((measurement == 0) | (measurement == 1)).any())
        op = BlurOperator(torch.tensor(kernel), *shape, torch.device("cpu"))
        center = tensor(z, shape)
        result = solve_weighted_split(op, tensor(y, shape), tensor(weights, shape), center, rho, 1.1,
                                      center, max_iters=400, measurement_box=True, atol=1e-11, rtol=1e-10)
        self.assertTrue(result.converged)
        np.testing.assert_allclose(result.image.numpy().ravel(), inverse @ measurement, atol=1e-8)
        self.assertTrue(((result.image < 0) | (result.image > 1)).any())


class StatisticsTests(unittest.TestCase):
    def test_kurtosis_observed_support_and_degeneracy(self):
        rng = torch.Generator().manual_seed(23)
        residual = torch.randn(20000, generator=rng)
        valid = torch.arange(residual.numel()) % 2 == 0
        contaminated = torch.where(valid, residual, torch.nan)
        self.assertEqual(pearson_kurtosis(residual, valid), pearson_kurtosis(contaminated, valid))
        self.assertAlmostEqual(pearson_kurtosis(residual, valid), 3.0, delta=0.15)
        self.assertIsNone(pearson_kurtosis(residual, ~torch.ones_like(valid)))
        self.assertIsNone(pearson_kurtosis(torch.full_like(residual, 0.1)))
        self.assertIsNone(pearson_kurtosis(residual[:32]))

    def test_detector_and_map_ignore_fills(self):
        rng = torch.Generator().manual_seed(2026)
        # Odd shape exercises the incomplete Haar block rule.
        image = 0.2 + 0.6 * torch.rand(1, 3, 73, 75, generator=rng)
        valid = torch.rand(1, 1, 73, 75, generator=rng) > 0.25
        changed = torch.where(valid, image, torch.nan)
        mask1, repaired1, ratio1 = detect_impulse_outliers(image, observed=valid)
        mask2, repaired2, ratio2 = detect_impulse_outliers(changed, observed=valid)
        torch.testing.assert_close(mask1, mask2, rtol=0, atol=0)
        torch.testing.assert_close(repaired1, repaired2, rtol=0, atol=0)
        self.assertEqual(ratio1, ratio2)
        est1 = estimate_poisson_gaussian_noise(image, valid)
        est2 = estimate_poisson_gaussian_noise(changed, valid)
        self.assertEqual(est1[:3], est2[:3])
        torch.testing.assert_close(est1[3], est2[3], rtol=0, atol=0)
        all_missing = torch.zeros_like(valid)
        a, b, sigma, variance_map = estimate_poisson_gaussian_noise(changed, all_missing, fallback_sigma=0.03)
        self.assertEqual((a, b, sigma), (0.0, 0.03**2, 0.03))
        torch.testing.assert_close(variance_map, torch.full_like(image, 0.03))
        collapsed = estimate_poisson_gaussian_noise(torch.ones(1, 1, 2, 1))
        self.assertTrue(torch.isfinite(collapsed[3]).all())

    def test_conditional_hqs_parity_with_road_candidates(self):
        y = torch.full((1, 1, 41, 39), 0.45)
        y[..., 12, 12] = 0.9
        op = BlurOperator(gaussian_kernel_2d(5, 1.2), *y.shape[-2:], y.device)
        road_mask, _, road_fraction = detect_impulse_outliers(y, min_road_thresh=0.14)
        self.assertEqual(float(road_mask[..., 12, 12]), 0.0)
        self.assertLess(road_fraction, 0.012)
        p1, p2 = RecordingPrior(), RecordingPrior()
        hqs, _ = run_pnp_solver(y, op, p1, PnPConfig(method="hqs", iters=4))
        swad, stats = run_pnp_solver(y, op, p2, PnPConfig(iters=4))
        self.assertEqual(stats["split_subproblems"], 0)
        self.assertEqual(stats["residual_triggers"], 0)
        self.assertEqual(len(p1.calls), len(p2.calls))
        for (im1, s1), (im2, s2) in zip(p1.calls, p2.calls):
            torch.testing.assert_close(im1, im2, rtol=0, atol=0)
            torch.testing.assert_close(s1, s2, rtol=0, atol=0)
        torch.testing.assert_close(hqs, swad, rtol=0, atol=0)

    def test_masked_outer_solver_ignores_fills(self):
        rng = torch.Generator().manual_seed(891)
        image = torch.rand(1, 1, 25, 28, generator=rng)
        m = torch.rand(image.shape, generator=rng) > 0.35
        blur = BlurOperator(motion_kernel_2d(9), *image.shape[-2:], image.device)
        for observed in (m, torch.zeros_like(m)):
            op = MaskedBlurOperator(blur, observed)
            y = blur.forward(image)
            changed = torch.where(observed, y, torch.nan)
            cfg = PnPConfig(iters=5, split_iters=5)
            a, stats_a = run_pnp_solver(y, op, RecordingPrior(), cfg)
            b, stats_b = run_pnp_solver(changed, op, RecordingPrior(), cfg)
            self.assertTrue(torch.isfinite(a).all())
            torch.testing.assert_close(a, b, atol=0, rtol=0)
            self.assertEqual(stats_a, stats_b)
            self.assertEqual(stats_a["split_subproblems"], 5)
            self.assertEqual(stats_a["prior_calls"], 5)


class SimulationTests(unittest.TestCase):
    def test_paired_corruption_truth_and_component_streams(self):
        x = torch.linspace(0.05, 0.95, 64).view(1, 1, 1, 64).expand(1, 3, 49, 64)
        op = IdentityOperator()
        options = dict(seed=117, gaussian_sigma=0.1, poisson_peak=25)
        initial = simulate_corruption(x, op, **options)
        mixed = simulate_corruption(x, op, impulse_rate=0.2, missing_rate=0.5, **options)
        repeat = simulate_corruption(x, op, impulse_rate=0.2, missing_rate=0.5, **options)
        self.assertTrue(torch.equal(mixed.observation, repeat.observation))
        self.assertTrue(torch.equal(initial.read_error, mixed.read_error))
        self.assertTrue(torch.equal(initial.shot_error, mixed.shot_error))
        keep = mixed.observed & ~mixed.impulse
        torch.testing.assert_close(initial.observation[keep], mixed.observation[keep])
        replacement = mixed.observation[mixed.observed & mixed.impulse]
        self.assertTrue(((replacement == 0) | (replacement == 1)).all())
        torch.testing.assert_close(mixed.variance, x / 25 + 0.1**2)
        self.assertFalse(initial.impulse.any())
        self.assertTrue(initial.observed.all())
        self.assertTrue((mixed.observation[~mixed.observed.expand_as(x)] == 0).all())


if __name__ == "__main__":
    torch.set_num_threads(1)
    unittest.main(verbosity=2)
