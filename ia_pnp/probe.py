"""Follow-up: eight-bit nearby laws and an independent data-step check."""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp
from scipy.stats import poisson

from simulate import PEAK, interval_mass, law, replacements, sensor


def profile():
    rows = []
    for x in (0.02, 0.50, 0.98):
        base = [x, 0.04, 0.04, 0.04]
        p = law(base, 256)
        for distance in (0.01, 0.03, 0.06):
            other = x + distance * (-1 if x > 0.5 else 1)
            def divergence(nuisance):
                q = law([other, *nuisance], 256)
                return np.sum(p * np.log(p / q))
            fit = minimize(divergence, base[1:], method="SLSQP",
                           bounds=[(0.001, 0.099), (0.001, 0.099), (0.02, 0.12)],
                           constraints=[dict(type="ineq", fun=lambda t: 0.10 - t[0] - t[1])],
                           options=dict(ftol=1e-11, maxiter=100))
            assert fit.success and sum(fit.x[:2]) < 0.100001
            k = float(fit.fun)
            rows.append(dict(x=x, other=other, fitted=fit.x.tolist(), kl=k,
                             known_nuisance_kl=float(divergence(base[1:])),
                             n64_lower_mse=distance**2 / 4 * max(0, 1 - np.sqrt(64*k/2))))
    return rows


def data_step():
    # Independent enumeration at a fixed count cutoff. Hyperprior shared by all pixels.
    levels = 16
    counts = np.arange(120)
    edges = np.r_[-np.inf, (np.arange(levels - 1) + 0.5) / (levels - 1), np.inf]
    specs = [(12, 0.06, 0.03, 0.05), (25, 0.10, 0.08, 0.01)]
    uniform, endpoint = replacements(levels)
    kernels = []
    for peak, read, u, e in specs:
        z = (edges[None, :] - counts[:, None] / peak) / read
        kernels.append((1 - u - e) * interval_mass(z[:, :-1], z[:, 1:]))
    def evaluate(x):
        probs, gammas, moments = [], [], []
        for (peak, _, u, e), kernel in zip(specs, kernels):
            joint = poisson.pmf(counts, peak*x)[:, None] * kernel
            p = joint.sum(axis=0) + u*uniform + e*endpoint
            probs.append(p)
            gammas.append(joint.sum(axis=0)/p)
            moments.append((counts @ joint)/p)
        return np.array(probs), np.array(gammas), np.array(moments)
    ref = sensor(0.35, levels, specs[0][1], specs[0][0])[0]
    expected = 0.92 * ref + 0.03*uniform + 0.05*endpoint
    assert np.max(np.abs(evaluate(0.35)[0][0] - expected)) < 2e-13
    hist = np.random.default_rng(278).multinomial(64, expected)
    center, rho = 0.6, 10
    def objective(x):
        log_evidence = np.log(evaluate(x)[0]) @ hist - np.log(2)
        return -logsumexp(log_evidence) + rho*(x-center)**2/2
    traces = []
    for start in (0.08, 0.85):
        x = start
        trace = [objective(x)]
        for _ in range(20):
            p, gamma, moments = evaluate(x)
            ell = np.log(p) @ hist
            posterior = np.exp(ell - logsumexp(ell))
            linear = posterior @ ((gamma @ hist) * np.array([s[0] for s in specs]))
            count = posterior @ (moments @ hist)
            b = linear - rho*center
            x = 2*count / (np.sqrt(b*b + 4*rho*count) + b)
            trace.append(objective(x))
        assert max(np.diff(trace)) < 1e-9
        traces.append(dict(start=start, final_x=x, objective=trace))
    return dict(histogram=hist.tolist(), traces=traces)


if __name__ == "__main__":
    path = Path(__file__).with_name("probe_results.json")
    path.write_text(json.dumps(dict(profile=profile(), data_step=data_step()),
                               indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(path)
