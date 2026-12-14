"""Equal-budget reference designs. Train and assess on disjoint intensity grids."""
import itertools
import json
from pathlib import Path

import numpy as np

from simulate import law


def white_jac(theta, levels, anchor):
    p = law(theta, levels, anchor)
    cols = []
    for step in 1e-5*np.eye(4):
        derivative = (law(theta+step, levels, anchor)-law(theta-step, levels, anchor))/2e-5
        cols.append(derivative/np.sqrt(p))
    return np.stack(cols, axis=1)


def efficiencies(theta, levels, designs):
    cache = {a:white_jac(theta, levels, a) for a in (None, *REFS)}
    values = []
    for nref, a, b in designs:
        jac = np.vstack([np.sqrt(64-nref)*cache[None], np.sqrt(nref/2)*cache[a],
                         np.sqrt(nref/2)*cache[b]])
        nuisance, scene = jac[:, 1:], jac[:, 0]
        residual = scene-nuisance@np.linalg.lstsq(nuisance, scene, rcond=1e-9)[0]
        values.append(float(residual@residual))
    return values


REFS = (0.05, 0.25, 0.50, 0.75, 0.95)


def main():
    designs = [(0, 0.05, 0.95)] + [(n, a, b) for n in (8, 16, 32)
                                     for a,b in itertools.combinations(REFS, 2)]
    output = {}
    for levels in (3, 256):
        panels = {}
        for panel, xs, rates in (("fit", [0.15,0.5,0.85], [0.04,0.04,0.06]),
                                 ("holdout", [0.08,0.35,0.65,0.92], [0.06,0.03,0.08])):
            panels[panel] = np.array([efficiencies(np.array([x,*rates]), levels, designs)
                                      for x in xs])
        idx = int(np.argmax(panels["fit"].min(axis=0)))
        controls = dict(selected=idx, all_scene=0, fixed_refs=designs.index((16,0.05,0.95)))
        output[str(levels)] = {key:dict(design=designs[j],
                                         fit=panels["fit"][:,j].tolist(),
                                         holdout=panels["holdout"][:,j].tolist())
                               for key,j in controls.items()}
    path = Path(__file__).with_name("design_results.json")
    path.write_text(json.dumps(output, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
