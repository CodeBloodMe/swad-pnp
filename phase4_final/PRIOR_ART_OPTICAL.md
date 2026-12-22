# Prior-art and proof review for the optical bounds article

## Decision

Proceed to independent review as a limits paper. The most defensible candidate is a joint result giving the exact multiplicative ambiguity for two different budgets, the critical allowance for a particular library including ties, and the way rectangular calibration uncertainty moves that threshold. Each ingredient has close precedents. The short proofs are a reason to expect scrutiny of how much is new. There is no basis for claiming the first use of directed counts, calibration guards, linear programming, or partial identification.

## Search and reduction checks

Search terms combined asymmetric limited-magnitude errors and directed distance, optimal recovery with observation errors, between-class modulus, sparse adversarial state estimation, saturated CCD stellar photometry, cosmic-ray rejection, PSF fitting and robust point-source deconvolution. Examined the following original works against the formulas in the manuscript. This is a targeted search and does not certify priority.

| Source | Overlap | Question left by that formulation |
|---|---|---|
| [Cassuto, Schwartz, Bohossian and Bruck](https://doi.org/10.1109/TIT.2010.2040971), Definition 2 and Proposition 3 in the [author version](https://www.paradise.caltech.edu/~ycassuto/publications/q_asym.pdf) | Directed counts for asymmetric channel errors. At unit slack with magnitude cap removed, two fixed equal-budget words give the same compatibility check. | Here the second word has unknown continuous scale. Optimizing its scale gives a ratio interval with two different counts and the maximizing optical face. A reduction to directed counts alone is insufficient evidence of novelty. |
| [Ettehad and Foucart](https://doi.org/10.1137/20M1328476), [Stark](https://www.stat.berkeley.edu/~stark/Preprints/resolution07.pdf) | Feasible-set inference and local optimization under bounded errors. | The maximal compatible center is standard. The quantity needing proof is the cost of larger protection classes under directed cap inflation. |
| [Cai and Low](https://arxiv.org/abs/math/0503662) | Adaptation with coverage on one class and length assessed on another. | Their statistical confidence interval setting motivates the two classes. Our loss is a deterministic scale ratio, and no distributional coverage is inferred. |
| [Fawzi, Tabuada and Diggavi](https://arxiv.org/abs/1205.5073), Proposition 2 | Two adversarial explanations can consume separate supports. | The optical question has one-sided inflation, finite slack and a scalar of interest. A support-union analogy does not establish the d−1 boundary. |
| [Bernstein and Fernandez-Granda](https://arxiv.org/abs/1707.00808) | Point-source recovery with outliers. | Recovering a support under source separation differs from limiting a single pixel with arbitrary nonnegative optical mixtures. |
| [Anderson, Appendix S](https://www.stsci.edu/files/live/sites/www/files/home/hst/instrumentation/acs/documentation/instrument-science-reports-isrs/_documents/isr2202.pdf) | An effective PSF and bleed-column information permit saturated stellar photometry. | That target is stellar flux. The present input can omit the entire central column. No claim of superior photometry is made. |
| [Rhoads](https://arxiv.org/abs/astro-ph/0002041), [van Dokkum](https://arxiv.org/abs/astro-ph/0108003), [Zhang and Bloom](https://arxiv.org/abs/1907.09500), [Kwon et al.](https://doi.org/10.3847/2515-5172/abf6c8) | Local filters and learned classification of cosmic rays. | Temporal labels do not determine whether an optical mixture fits the caps. Different operating points cannot rank detectors. |

## Adversarial proof checks

1. A cap equal to the tightness boundary consumes no budget. Count strict excesses, including ties at the order statistic. With unrestricted protection the reverse order statistic is defined as zero.
2. At an unknown brightness ratio the smallest common cap is the coordinatewise maximum. Both tightness conditions are monotone under decreasing the common cap down to that maximum. This justifies eliminating the observations.
3. In the two-column sharpness segment, the middle coordinate forces the unit and bright endpoints at equality. The claim is uniform over positive libraries and does not assert realizability of the segment by an actual telescope. All 96 small tests in fields/boundary.csv passed.
4. At fixed profile weights the entire multiplicative box is attainable by multiplying each coordinate across all columns by the same coordinate-specific factor. This step would fail for errors tied across coordinates. The pointwise factor and minimax effective allowance scale differently. The independent corner enumeration in fields/allowance_test.csv also checks infeasibility.
5. A single winning pair can overestimate the transition. The three-column tie in the article has two winners suggesting factors 1 and 2. The smaller one decides the threshold. On caps (1,4) the pointwise optima still differ by a factor of two. The exact active-face algorithm checks all winning supports and requires nonsingular rational elimination on the two grids. A positive-dimensional face needs the feasibility test in the paper.
6. Equal library protection forces the ordering of the comparison rules. Only its magnitude is an empirical result. On held-out spatial nodes both geometric rules avoided the 200 violations of the pointwise estimate. The primary measured advantage is conditional and cannot support a claim of calibrated safety.

The new results have internal derivations, adversarial examples and numerical checks. The earlier formal developments do not verify the new real-valued optimization arguments. An independent mathematical and instrument review remains outstanding.
