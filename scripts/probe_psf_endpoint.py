"""Development examples for an upper-endpoint feasibility test. Units of white level."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog


def upper_bound(kernel, neighbors, caps):
    # output j observes sum_t kernel[t] * x[j-t]. Include all influencing pixels.
    left = min([0, *neighbors]) - len(kernel) + 1
    right = max([0, *neighbors])
    def row(position):
        values = np.zeros(right - left + 1)
        for tap, coefficient in enumerate(kernel):
            values[position - tap - left] = coefficient
        return values
    design = np.stack([row(j) for j in neighbors])
    center = row(0)
    primal = linprog(-center, A_ub=design, b_ub=caps, bounds=(0, None))
    if primal.status == 3:
        return None
    if not primal.success:
        raise RuntimeError(primal.message)
    dual = linprog(caps, A_ub=-design.T, b_ub=-center, bounds=(0, None))
    if not dual.success or not np.isclose(-primal.fun, dual.fun, atol=1e-9):
        raise RuntimeError("Primal and dual bounds disagree")
    return float(dual.fun)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = [
        ("isolated upper code in a dark pair", [.5, .5], [-1, 1], [.15, .20], .35),
        ("compatible upper code in a bright pair", [.5, .5], [-1, 1], [.60, .60], 1.20),
        ("loss of one neighboring measurement", [.5, .5], [-1], [.15], None),
        ("identity camera response", [1.], [-1, 1], [.15, .20], None),
        ("concentrated two-tap blur", [.9, .1], [-1, 1], [.15, .20], .15 / 9 + 1.8),
    ]
    rows = []
    for name, kernel, neighbors, caps, expected in cases:
        upper = upper_bound(kernel, neighbors, caps)
        assert ((upper is None and expected is None) or
                (upper is not None and expected is not None and np.isclose(upper, expected)))
        rows.append(dict(case=name, kernel=kernel, neighbor_indices=neighbors, caps=caps,
                         optical_upper_bound=upper, unbounded=upper is None,
                         rules_out_genuine_clip=upper is not None and upper < 1.0))
    args.output.write_text(json.dumps(dict(threshold=1, center_noise=0, rows=rows),
                                      indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
