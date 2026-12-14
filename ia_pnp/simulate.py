"""Finite sensor experiments. Run with the project's NumPy/SciPy environment."""
import json
import platform
import sys
from pathlib import Path
from time import perf_counter

import numpy as np
import scipy
from scipy.special import expit, log_ndtr, ndtr
from scipy.stats import poisson


SEED = 73104
TRIALS = 12000
TOL = 1e-13
PEAK = 20


def interval_mass(lo, hi):
    """Use the smaller tail and expm1 for subtraction of nearby log CDFs."""
    right = lo > 0
    top = log_ndtr(np.where(right, -lo, hi))
    bottom = log_ndtr(np.where(right, -hi, lo))
    return np.exp(top) * -np.expm1(bottom - top)


def sensor(x, levels, read, peak=PEAK, tol=TOL):
    rate = peak * x
    counts = np.arange(int(poisson.isf(tol, rate)) + 1)
    weights = poisson.pmf(counts, rate)
    edges = np.r_[-np.inf, (np.arange(levels - 1) + 0.5) / (levels - 1), np.inf]
    standardized = (edges[None, :] - counts[:, None] / peak) / read
    mass = interval_mass(standardized[:, :-1], standardized[:, 1:])
    bins = weights @ mass
    clipped = np.array([weights @ ndtr(-counts / (peak * read)),
                        weights @ ndtr((counts / peak - 1) / read)])
    return bins / weights.sum(), clipped / weights.sum(), poisson.sf(counts[-1], rate)


def replacements(levels):
    uniform = np.ones(levels) / (levels - 1)
    uniform[[0, -1]] *= 0.5
    endpoints = np.zeros(levels)
    endpoints[[0, -1]] = 0.5
    return uniform, endpoints


def law(params, levels, anchor=None):
    x, u, e, read = params
    g = sensor(x if anchor is None else anchor, levels, read)[0]
    uniform, endpoints = replacements(levels)
    return (1 - u - e) * g + u * uniform + e * endpoints


def find_alias(a, cap):
    target = law(a, 3)
    candidates = []
    for x in np.linspace(0.05, 0.45, 401):
        g = sensor(x, 3, a[3])[0]
        w = (target[0] - target[2]) / (g[0] - g[2])
        u = 2 * (target[1] - w * g[1])
        e = 1 - w - u
        if min(u, e, w) > 0.001 and u + e <= cap:
            candidates.append([x, u, e, a[3]])
    return max(candidates, key=lambda b: abs(a[0] - b[0]))


def classification(params, levels):
    x, u, e, read = params
    g, clipped, _ = sensor(x, levels, read)
    uniform, endpoints = replacements(levels)
    w = 1 - u - e
    true_clip = np.zeros(levels)
    true_clip[[0, -1]] = w * clipped
    joint = np.array([w * g - true_clip, true_clip, u * uniform, e * endpoints])
    return dict(error=float(1 - joint.max(axis=0).sum()),
                low_posterior=(joint[:, 0] / joint[:, 0].sum()).tolist(),
                high_posterior=(joint[:, -1] / joint[:, -1].sum()).tolist())


def design(levels, anchored):
    return [(levels, None, 64)] + ([(levels, x, 32) for x in (0.05, 0.5, 0.95)] if anchored else [])


def information(params, blocks):
    jac = []
    for levels, anchor, n in blocks:
        p = law(params, levels, anchor)
        columns = []
        for step in np.eye(4) * 1e-5:
            deriv = (law(params + step, levels, anchor) - law(params - step, levels, anchor)) / 2e-5
            columns.append(deriv * np.sqrt(n / p))
        jac.append(np.stack(columns, axis=1))
    jac = np.vstack(jac)
    nuisance = jac[:, 1:]
    residual = jac[:, 0] - nuisance @ np.linalg.lstsq(nuisance, jac[:, 0], rcond=1e-9)[0]
    return dict(profile_information=float(residual @ residual),
                singular_values=np.linalg.svd(jac, compute_uv=False).tolist())


def risks(worlds, blocks, rng):
    """Two simple hypotheses, iid conditional on each fixed world."""
    xa, xb = [p[0] for p in worlds]
    mid = (xa + xb) / 2
    out = []
    kl = 0.0
    for truth in (0, 1):
        llr = np.zeros(TRIALS)
        for levels, anchor, n in blocks:
            pa, pb = [law(w, levels, anchor) for w in worlds]
            ratio = np.log(pb / pa)
            # Exact three-code equality is known analytically. Eliminate rounding tie breaks.
            if max(abs(pa - pb)) < 1e-12:
                ratio.fill(0)
            llr += rng.multinomial(n, (pa, pb)[truth], TRIALS) @ ratio
            if truth == 0:
                kl -= n * float(pa @ ratio)
        post_b = expit(llr)
        # C_alpha = {h : p_h/q >= .05}, q = (p_A+p_B)/2.
        keep_a, keep_b = 2 * expit(-llr) >= 0.05, 2 * post_b >= 0.05
        target = worlds[truth][0]
        actions = dict(midpoint=np.full(TRIALS, mid), plugin=np.where(llr > 0, xb, xa),
                       integrated=xa + (xb - xa) * post_b,
                       skew_prior=xa + (xb - xa) * expit(llr - np.log(9)),
                       projected=np.where(keep_a & keep_b, mid, np.where(keep_a, xa, xb)))
        result = {}
        for name, action in actions.items():
            loss = (action - target) ** 2
            result[name] = dict(mse=float(loss.mean()), se=float(loss.std(ddof=1) / np.sqrt(TRIALS)),
                                harm=float(np.mean(loss > (mid - target) ** 2 + 1e-15)))
        result["retain_both"] = float(np.mean(keep_a & keep_b))
        result["truth_excluded"] = float(np.mean(~(keep_a, keep_b)[truth]))
        out.append(result)
    return dict(world_a=out[0], world_b=out[1], kl_a_b=kl,
                equal_prior_mse={key: (out[0][key]["mse"] + out[1][key]["mse"]) / 2
                                 for key in actions})


def benchmark():
    records = []
    for peak in (5, 20, 100):
        grid = np.linspace(0, 1, 64)
        start = perf_counter()
        rows = [sensor(x, 256, 0.025, peak) for x in grid]
        elapsed = perf_counter() - start
        approx_tv, ref_err = [], []
        edges = (np.arange(255) + 0.5) / 255
        for x, (p, _, _) in zip(grid, rows):
            gaussian = np.diff(np.r_[0, ndtr((edges - x) / np.sqrt(0.025**2 + x / peak)), 1])
            approx_tv.append(0.5 * np.abs(gaussian - p).sum())
            ref = sensor(x, 256, 0.025, peak, 1e-15)[0]
            ref_err.append(np.max(np.abs(ref - p)))
        assert max(ref_err) < 2e-13
        records.append(dict(peak=peak, seconds=elapsed, max_tail=max(r[2] for r in rows),
                            mass_err=max(abs(1 - r[0].sum()) for r in rows),
                            max_reference_error=max(ref_err), gaussian_tv_max=max(approx_tv),
                            gaussian_tv_median=float(np.median(approx_tv))))
    return records


def main():
    a = np.array([0.25, 0.35, 0.25, 0.12])
    b = np.array(find_alias(a, 0.85))
    mild = np.array([0.25, 0.04, 0.04, 0.12])
    mild_b = find_alias(mild, 0.10)
    rng = np.random.default_rng(SEED)
    output = dict(seed=SEED, trials_per_world=TRIALS, python=sys.version.split()[0],
                  numpy=np.__version__, scipy=scipy.__version__, platform=platform.platform(),
                  processor=platform.processor(), world_a=a.tolist(), world_b=b.tolist(),
                  mild_a=mild.tolist(), mild_b=mild_b, designs={})
    for name, pair in (("main", (a, b)), ("mild", (mild, mild_b))):
        pa, pb = [law(p, 3) for p in pair]
        assert max(abs(pa - pb)) < 1e-12 and abs(pair[0][0] - pair[1][0]) > 0.001
        output[name] = dict(law=pa.tolist(), max_difference=max(abs(pa - pb)),
                            minimax_mse=((pair[0][0] - pair[1][0]) / 2) ** 2,
                            labels=[classification(p, 3) for p in pair])
    for levels, anchored in ((2, False), (3, False), (3, True), (16, False), (256, False)):
        blocks = design(levels, anchored)
        key = str(levels) + ("_anchors" if anchored else "")
        output["designs"][key] = dict(information=information(a, blocks), risks=risks((a, b), blocks, rng))
    assert output["designs"]["3"]["information"]["profile_information"] < 1e-12
    assert output["designs"]["3"]["risks"]["world_b"]["projected"]["harm"] == 0
    assert output["designs"]["16"]["information"]["profile_information"] > 1
    output["benchmark"] = benchmark()
    path = Path(__file__).with_name("results.json")
    path.write_text(json.dumps(output, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
