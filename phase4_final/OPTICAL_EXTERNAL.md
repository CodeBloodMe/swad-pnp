# Independent camera evidence and mathematical priority

**Recommendation — revise as an optical limits paper.** The new experiment falsifies a general claim of improved detection by the one-deletion rule. The strongest contribution to pursue is the exact fixed-width loss for two sources and a missing center. No claim of first discovery is warranted.

## Independent test

We selected seven sequences from the public [LCO CR dataset](https://doi.org/10.5281/zenodo.5034763) by Xu, McCully, Dong, Howell and Sen. The [frozen local plan](LCO_PROTOCOL.md) specifies selection and comparisons. This was an internal protocol before image scoring, without an external registration. The original cameras, Andor and Stellina, played no part in this test. The LCO telescope classes here have five 0.4 m and two 2 m sequences across five sites. The archive suffix says 11frms but each selected product distributes three science planes with matching masks. We checked their ORIGNAME identifiers. The 21 exposures contain 118,002,018 readings.

[Xu et al., Appendix A](https://arxiv.org/pdf/2106.14922) describe nearest-neighbor registration, temporal differences, dilation and source masking. The [mask specification](https://cosmic-conn.readthedocs.io/en/latest/source/lco_cr_dataset.html) lists ignore bits, including sources and hot pixels. The labels are algorithmic. These calibrated images test transfer to transient bright peaks. They cannot establish whether a white code at a permanent defect came from clipping or digital replacement. Only three repeat-source candidates reached header saturation.

### Results at the frozen primary settings

There were 15,799 unignored cosmic-ray mask pixels. Among 64,992 selected bright local maxima there were 2,910 unignored labelled peaks, 25,626 unignored unmarked peaks and 22,914 repeat-source proxies. Other ignored candidates do not enter those groups. Repeat-source proxies require signal above the companion-frame threshold within one pixel in both other frames. A source flag is a warning, since a transient can coincide with a star.

| Single-frame rule | Labelled peaks flagged | Unmarked peaks flagged | Repeat-source flags | Labelled abstentions |
|---|---:|---:|---:|---:|
| Opposite or collinear pairs | 2,139 | 107 | 421 | 0 |
| Upper only | 2,153 | 107 | 421 | 0 |
| All lower sites | 1,215 | 105 | 176 | 984 |
| One deletion | 1,701 | 105 | 186 | 452 |
| One deletion with upper fallback | 2,153 | 107 | 428 | 0 |
| Default L.A.Cosmic | 2,700 | 19,555 | 696 | 0 |

The upper-only test recovers 74.0% of labelled **peaks**, versus 58.5% for one deletion. Neither is a whole-mask recall. One deletion added no labelled peak, and all 452 losses were abstentions. The loss occurred in every sequence. Fallback keeps all upper-only flags and adds seven repeat-source warnings. At fractions 0.6, 0.8 and 1.0 of header-derived width with five noise units the net changes from one deletion were −259, −452 and −600. At fraction 0.8 and three noise units the change was −754. No settings were selected by outcome.

The [post hoc audit](optical_lco_audit.csv) found 452 losses among 2,325 peaks with at least two other CR labels in the patch and zero among 585 with fewer. Label dilation can inflate the apparent cluster size. This association cannot identify a causal mechanism. Among unmarked peaks L.A.Cosmic flagged 19,530 of 23,311 on the 0.4 m instruments and 25 of 2,315 on the 2 m instruments. Only 352 and 639 unmarked peak positions respectively had a candidate maximum within one pixel in both other exposures. The counts alone imply no positive lower bound on overlap with L.A.Cosmic flags. The large discrepancy remains unresolved. Do not count all disagreements as errors or declare a winner from unmatched default operating points.

[Per-exposure table](optical_lco.csv) · [Summary](optical_lco_summary.json) · [Selected disagreements](optical_lco_cases.csv) · [Camera protocol](LCO_PROTOCOL.md)

## What survives the priority check?

The [proof](../submission/final/optical_twospot.tex) concerns arbitrary positive strengths and locations of two Gaussian spots, each at exactly the assumed minimum width, in the point-sampled model. Competitors can use arbitrarily many spots of width at least the floor. All noncentral samples are exact with no censoring. There is no claim that the true source distribution is uniquely recovered.

| Primary source or standard argument | What it already supplies | Consequence here |
|---|---|---|
| [Castano, Paksoy and Zhang, Proposition 1](https://arxiv.org/pdf/1407.2800) | Three-variable correlation and angle inequalities | The five-neighbor inequality itself is an application. |
| [So and Xu, Corollary 2.4](https://arxiv.org/pdf/1308.3193) | A rank-two doubly nonnegative matrix has a nonnegative two-dimensional factor | The strictly positive coordinates and inverse log map explain physical attainment. This is a small specialization. |
| [di Dio](https://arxiv.org/abs/1804.07058) and [Plonka et al.](https://num.math.uni-goettingen.de/plonka/pdfs/general-Prony-revised-sw.pdf) | Mixture moment geometry and structured exponential sampling | Neither the measure formulation nor exponential lifting warrants a novelty claim. |
| [Eftekhari, Bendory and Tang](https://arxiv.org/pdf/1805.09513) and [Kurmanbek and Robeva](https://arxiv.org/abs/2210.09979) | Positive source recovery from separable measurements. The former gives a sufficient full-grid result with at least 2K+1 samples per axis for K sources under its conditions. | A missing-center upper endpoint with asymmetric constraints is a different objective. The eight-neighbor result makes no claim of full recovery with fewer samples. |
| Dirichlet approximation by circular gaps | A slope difference on a square lattice has a small projection. | The packing step is classical. The fixed sensor ceiling, unequal weights, worst-case optimum and matching optical configuration are the parts to assess together. |

The most defensible candidate is a **sharp comparison within the same physical model**. Eight neighbors retain the exact center ceiling after deleting any single lower limit. With upper limits only, the worst admissible center over two-source generators of true center c on a radius n square is c cosh(m_n), with m_n given in the paper. The information loss decreases at least quadratically in inverse window radius at fixed width and c. The supremum construction may approach clipping arbitrarily closely. Treating a clipped code as an exact ceiling would invalidate the argument.

The search covered positive super-resolution, rank-two factorizations, truncated moments, correlation completion, Gaussian sampling, local outlier rejection and lattice approximation. Priority remains open, especially for equivalent results in positive exponential interpolation with missing data. A theorem covering the same punctured grid and asymmetric caps, or a direct standard corollary for the optimized loss, would reduce the claim.

### Numerical checks and next decision

[210 extrema](optical_twospot_grid.csv) were checked by independent log-affine linear programs on five window radii. [Random scenes](optical_twospot_random.csv) included 4,401 retained unsaturated cases of 12,000 generated, with another 250 linear programs on the first 50 retained per width. The guarded 3 by 3 calculation had maximum error 1.20e-6. Only one of the 4,401 noiseless trials failed to exclude white using caps alone. This is a conditional sample, strongly affected by retaining only subwhite neighbors. At 12 bits the additional tolerances widen the intervals around rounded observations. They do not simulate new noise draws.

The next decisive test is external, exposure-bracketed and dithered imaging of close pairs with separately measured point spread and dark frames. Select pairs prospectively by the fixed-width boundary and report an unselected control stratum. Check whether measurement intervals and width uncertainty still permit separation before claiming practical value. A second priority is a stability bound with pixel integration and a mismatch between the actual and assumed width.

## Reproduction

Run in a fresh checkout with the locked Python environment, Windows curl.exe and HTTP range support. The fetcher reads the final 4 MiB of the archive and selected members only. It verifies member sizes and ZIP CRCs. SHA-256 values are stored in the per-exposure table. The entire 43 GB archive was not downloaded or hashed. Raw data stay under data/lco. The scoring script resumes from local per-sequence JSON files under data/lco/scores. Use a fresh score directory when changing the implementation. The final aggregation script works from the saved CSV alone.

~~~powershell
uv run --frozen python scripts/optical_lco_fetch.py all
uv run --frozen python scripts/optical_lco.py
uv run --frozen python scripts/optical_lco_check.py
uv run --frozen python scripts/optical_lco_audit.py
uv run --frozen python scripts/optical_twospot.py
~~~
