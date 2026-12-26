# Prior-art and proof review for the optical bounds article

## Noise extension and closest overlap

The follow-up search targeted minimax one-sided confidence intervals with quantile loss, between-class moduli, Poisson inverse problems under physical constraints, strict bounds, affine estimation with exponential moments, and adversarial contamination. The following original papers delimit the contribution.

| Prior result | Consequence for our claim |
|---|---|
| [Armstrong and Kolesár, Optimal inference in a class of regression models](https://www.princeton.edu/~mkolesar/papers/optimal.pdf), section on one-sided intervals | Already compares a coverage class and a smaller evaluation class using a quantile of excess length in Gaussian regression. The statistical criterion itself is established. Our nonconvex unions, multiplicative loss and Poisson means require a separate argument. |
| [Kuusela and Stark](https://arxiv.org/abs/1512.00905) and [Stanley, Patil and Kuusela](https://arxiv.org/abs/2111.01091) | Confidence-set inversion and optimized affine endpoints are established. Our square-root intervals are a conservative proof device. We make no claim of shortest finite-flux intervals. |
| [Juditsky and Nemirovski](https://arxiv.org/abs/0908.3108), especially the Poisson observation example | Exponential-moment design of affine estimators has a strong precedent. Mapping an existing nonnegative filter into the Poisson/read-noise bound is an application. |
| [Jiang, Raskutti and Willett](https://pages.cs.wisc.edu/~raskutti/publication/PhotonCSMinimax.pdf) | Intensity-dependent minimax analysis is established for sparse reconstruction. The loss and target here are one-sided and the leading ambiguity can remain nonzero. |
| [Chen, Gao and Ren](https://arxiv.org/abs/1511.04144) | A modulus of contamination and testing lower bounds are classical. Their distributional contamination model differs from a finite set of inflated mean coordinates. |

The strongest additional candidate is the equality of the leading noisy factor to the deterministic two-budget ratio plus matching order of the excess, uniformly over unbounded positive inflation on a fixed stencil. The proof uses an extremal common mean, a small multiplicative perturbation for the lower bound and a finite family of dual multipliers for the upper bound. Positivity, fixed dimension and a fixed finite library are essential to the uniform argument. A direction that approaches zero as brightness grows need not have the same rate. Arbitrary post-read adversarial replacement is outside this experiment.

The spatial guard and its scaling formula are robust optimization adaptations. The finite-bank exponential bound is separate from the rate-attaining procedure. No priority claim is made for the individual transformations, the inverse-square-root rate alone, or choosing fewer directions. A direct prior result for this exact nonconvex class and leading constant would reduce the contribution. The search is targeted and does not certify originality. Independent mathematical review remains necessary.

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
