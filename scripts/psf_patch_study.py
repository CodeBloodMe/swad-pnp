"""Compare upper-code tests on paired 2D optical features, with no image prior."""
import csv
from pathlib import Path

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


def run():
    rng = np.random.default_rng(23617)
    y, x = np.mgrid[-4:5, -4:5]
    eps = .015
    codes = 4095
    cut = 1-.5/codes
    train, kernel = design(.95)
    neighbors = np.arange(25) != 12
    fixed = witness(train[neighbors], train[12], np.ones(24))
    records = []
    for split in ("development", "evaluation"):
        for width in (.80, .95, 1.10):
            actual, _ = design(width)
            for index in range(80):
                theta = rng.uniform(0, np.pi)
                axis = x*np.cos(theta)+y*np.sin(theta)-rng.uniform(-.5,.5)
                features = [np.exp(-((x-rng.uniform(-.5,.5))**2+
                                      (y-rng.uniform(-.5,.5))**2)/.4),
                            np.exp(-axis**2/.5), (axis>=0).astype(float),
                            (x*x+y*y<10).astype(float)]
                feature = features[index%4].ravel()
                background = rng.uniform(.08,.42)
                noise = rng.uniform(-eps,eps,25)
                for label in ("optical","overwrite"):
                    level = rng.uniform(1.02,1.32) if label=="optical" else rng.uniform(.55,.97)
                    clean = background + feature*((level-background)/(actual[12]@feature))
                    analog = actual@clean + noise
                    obs = np.rint(np.clip(analog,0,1)*codes)/codes
                    assert (obs[12]==1) == (label=="optical")
                    obs[12] = 1
                    usable = neighbors & (obs<1)
                    caps = obs+.5/codes+eps
                    weights = witness(train[usable], train[12], caps[usable]) if usable.any() else None
                    upper = np.inf if weights is None else weights@caps[usable]
                    fixed_upper = (np.inf if np.any((fixed>1e-10)&(obs[neighbors]==1))
                                   else fixed@caps[neighbors])
                    records.append(dict(split=split,width=width,pair=index,feature=index%4,label=label,
                                        adaptive=int(upper+eps<cut-1e-7),
                                        fixed=int(fixed_upper+eps<cut-1e-7),
                                        score=float(1-kernel@obs)))
    # Every candidate has code one. Varying the delta coefficient in the
    # PSF-minus-delta filter shifts all scores by the same constant.
    threshold=max(r["score"] for r in records if r["split"]=="development"
                  and r["label"]=="optical" and r["width"]==.95)
    for r in records:
        r["linear"]=int(r["score"]>threshold)
    path=Path(__file__).resolve().parents[1]/"phase4_final/psf_patch_study.csv"
    with path.open("w",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)
    for width in (.80,.95,1.10):
        for label in ("optical","overwrite"):
            group=[r for r in records if r["split"]=="evaluation" and r["width"]==width and r["label"]==label]
            print(width,label,len(group),*[sum(r[m] for r in group) for m in ("adaptive","fixed","linear")])


if __name__=="__main__":
    run()
