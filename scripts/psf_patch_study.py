"""Shared finite Gaussian design matrix and nonnegative dual witness."""



import numpy as np
from scipy.optimize import linprog


def design(width):
    y, x = np.mgrid[-2:3, -2:3]
    kernel = np.exp(-(x*x+y*y)/(2*width**2))
    kernel /= kernel.sum()
    rows = []
    for i, j in np.ndindex(5, 5):
        patch = np.zeros((9, 9))
        patch[i:i+5, j:j+5] = kernel
        rows.append(patch.ravel())
    return np.array(rows), kernel.ravel()


def witness(rows, center, prices):
    fit = linprog(prices, A_ub=-rows.T, b_ub=-center, bounds=(0, None),
                  options={"primal_feasibility_tolerance": 1e-10,
                           "dual_feasibility_tolerance": 1e-10})
    if fit.status == 2:
        return None
    if not fit.success:
        raise RuntimeError(fit.message)
    if np.min(rows.T @ fit.x-center) < -1e-8:
        raise ArithmeticError("Invalid optical bound")
    return fit.x
