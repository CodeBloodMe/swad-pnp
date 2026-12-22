# Missing-center recovery and the cost of fault protection

## Decision

The four-deletion two-thirds exponent is sharp for the paired ceiling. It is false as a universal minimax lower bound when the estimator is promised that all lifted caps are accurate relative to a bounded two-spot reference scaled by the true center. A single axis gives linear order even with no reliable lower measurements. The sharp first-order coefficient concerns exact sparse signals on an axis with one-sided cap uncertainty. Neither that constant nor the corresponding lower bound transfers unchanged to 24 measurements.

The axial estimator leaves open the problem of protecting all positive mixtures while adapting to accurate two-spot data. At even order its exact-moment inequality points in the wrong direction for a protective upper bound. The [subsequent site rule](OPTICAL_SITE_STUDY.md) resolves the four-fault question under accurate caps by retaining usable lower readings. The optimum over all protective rules at five remains open.

## Prior-art assessment

The search targeted missing moments in exponential sums, generalized Prony methods, sparse positive measures, polynomial interpolation and estimation without separation, strong Hamburger gaps, pointwise Remez inequalities, and finite-dimensional copositivity. The comparisons here use original manuscripts or author-hosted publications.

| Work | Overlap | What it does not establish in the cited result |
|---|---|---|
| [Plonka, Stampfer and Keller](https://num.math.uni-goettingen.de/plonka/pdfs/general-Prony-revised-sw.pdf) | Annihilators and generalized samples of sparse expansions | Sharp sup-norm conditioning of a single central value at the punctured integer samples |
| [de Castro and Gamboa](https://ydecastro.github.io/research/paper4.pdf) | Generalized moments and dual polynomial certificates for recovering measures | The same sharp central-mass modulus under bounded positive nodes |
| [Zalar, strong moment problem](https://arxiv.org/abs/2101.00486) and [ordinary moments with gaps](https://arxiv.org/abs/2007.11846) | Existence of representing measures under incomplete moment information. Multiplying the measure by a power converts our axis to an ordinary middle gap | The strong one-gap cases singled out in the abstract omit a moment adjacent to an endpoint. The objective here is sharp deterministic sensitivity of the missing mass under a sparsity promise |
| [Wu and Yang](https://arxiv.org/abs/1807.07237) | Polynomial interpolation, moment comparison and statistical minimax analysis for mixtures | Their distributional Wasserstein results do not directly imply the sharp deterministic one-sided coefficient here |
| [Borwein and Erdélyi](https://people.tamu.edu/~terdelyi/papers-online/remez7.pdf) | Pointwise control of exponential sums | Their Remez theorem uses a positive-measure set. Our design has exactly 2r discrete sample points |
| [Eftekhari, Bendory and Tang](https://arxiv.org/abs/1805.09513) | Positive sparse image recovery and stability | Theorem 12 discusses separation for a different recovery target |
| [Hiriart-Urruty and Seeger](https://www.math.univ-toulouse.fr/~jbhu/Copositivity_SIREV.pdf) | Proposition 2.2 supplies the order-three test | This computation is established machinery |

**Priority remains unverified.** The candidate contribution is the sharp constant for the punctured axis, its attainment in the limit through distinct interior nodes, the one-sided half-constant, and the separation between restricted estimation and robust optical certificates. Annihilators, positive squares, interpolation, two-point lower bounds and moment completion are established ideas. A specialist review should check equivalent formulations as generalized quadrature sensitivity, optimal recovery of exponential polynomials or total positivity before asserting priority.

## Reproduction

Use the existing verified WFC3 FITS and SIDD-CC noisy/reference RAW files. From the project root run the following commands in the locked environment.

```
python scripts/optical_mass_check.py
python scripts/optical_mass.py
python scripts/optical_mass_bridge.py
python scripts/optical_mass_budgets.py
python scripts/optical_manuscript_check.py
```

- [Tangent identities](optical_mass_tangent.csv) use exact fractions to check the polynomial and derivative identities for r = 1 through 8. [Numerical checks](optical_mass_numerics.csv) cover coincident, nearly coincident and distinct nodes. The general proof is analytic. No additional Lean coverage is claimed.
- [Camera summaries](optical_mass_camera.csv), [predictions](optical_mass_detail.csv) and [RAW coordinates](optical_mass_sites.csv) use one site per eligible RAW block. The field named mae stores the median absolute relative error. Signed is the median relative excess. WFC3 rows follow position then phase order. Exact profiles and selected noisy smartphone blocks are different experiments. SIDD-CC references are proxies, and selected maxima are subject to selection bias.
- [Matched geometry](optical_mass_bridge.csv) and [summary](optical_mass_bridge_summary.csv) compare the same 12 phase pairs. The first matched calculation at K=1 failed because the nominal maximum projected slope is 0.5/0.66688², about 1.124. The corrected comparison uses K=1.25 across all matched settings. The independent, off-model single-profile and smartphone checks keep K=1. This choice does not affect any paired ceiling. Profile sums are constructed from measured responses, not newly captured two-star images.
- [Budget sweep](optical_mass_budgets.csv) shows the surviving-group diagnostic at a relative tolerance of 1e-6. Tighter counts non-abstaining cases only. The median is over available estimates and can change when abstentions occur. At width 0.8 and half-width 0.015 on RAW, dropping protection increased tightening from 3 to 747 cases with 26 abstentions. The WFC3 profiles had no abstentions at the primary setting. This identifies mechanisms for the observed loss of gain. It cannot establish the cause of every ACS or LCO detection error.

Next test whether a globally valid upper certificate can exploit the full collection of moments at four faults. Separately, repeat the center experiment with physical two-source exposures at known separations, an independently measured local response and short exposures that stay unsaturated.
