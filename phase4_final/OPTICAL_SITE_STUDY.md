# How much does an unreliable neighbor cost?

The [paper](../submission/final/optical_limits.pdf) asks how bright a missing center can be under specified local optical and sensor constraints. A decision excludes a class of optical explanations. It does not determine whether the artifact came from a cosmic ray, hot pixel or another process.

## Main claim and the hardest competing explanation

Under a finite library of positive neighbor-to-center ratios, any nonnegative optical mixture has a normalized response in the convex hull. All neighboring upper limits are valid. At most k of d are arbitrarily loose, and the others overstate their true values by at most a factor γ. For an upper bound required to cover every valid cap vector, the sharp worst-case inflation factor is γ times the largest of the positive-filter programs in Theorem 1. Minimizing over the whole bank simultaneously attains the optimum for all k. The pointwise mixture program can be tighter on individual patches.

It is fair to ask whether this pessimism is caused by requiring protection even for explanations with more than k faults. Theorem 2 gives the precise answer. For a unit-center scene x and brighter scene ry the smallest common caps are the coordinatewise maxima. Let a be the sorted ratios x/y. The largest possible r is γ times the (k+1)st smallest ratio, provided the (d−ℓ)th smallest is at most γ² times that ratio. Here ℓ is the protection budget, k the precision budget, and a zeroth order statistic is set to zero. Maximize over both mixtures. The overlap condition disappears when k+ℓ≥d−1. The two-profile example in the proof makes this threshold sharp. In particular, a known budget cannot help once 2k≥d−1. At smaller budgets it may help, so optimality of one universal bank does not imply cost-free adaptation to a known budget.

The [exact results](optical_response_exact.csv) and [rational certificates](optical_response_rational.json) use the even positions of the F606W focus library at γ=1. For the core dictionary, knowing the budget reduces the optimal factor from 2.24141 to 1.54118 at zero faults and from 2.40494 to 2.23730 at one. The expanded-grid values at one differ only in the fourth decimal place, 10.82990 versus 10.82973. For every k from two through seven on both dictionaries, a maximizing pair for unrestricted protection already meets both budgets. This is an exact equality for the finite files. The two- and three-site results exceed what the dimension argument alone implies.

For each of 510 nonnegative and 130 signed programs the solver proposed active rows. We solved the corresponding systems over rational numbers, checked nonnegativity and both directed fault sets, and verified the matching upper filter on every stored profile. Positive binary32 samples are converted to integers by an exactly checked power-of-two scaling. Outward rounding of the rational filter coefficients and integer dot products screen easy rows with checked overflow bounds. Every other row is compared as a fraction. The rational file contains both centers' component indices and masses, support sets, signed filters and optimal values. These checks address arithmetic error. They cannot validate the optical model. The earlier [floating-point sensitivity](optical_response_common.csv) and [signed fits](optical_signed_filter.csv) use a small tolerance, superseded for the main table by the rational verification.

## What was known

* [Stark, Generalizing resolution](https://www.stat.berkeley.edu/~stark/Preprints/resolution07.pdf) studies conservative inverse inference. Feasible sets, linear programming duality and extremizing a functional over compatible objects are established methods.
* [Cai and Low](https://arxiv.org/abs/math/0503662) use between-class and ordered moduli for adaptive confidence intervals. Distinguishing the class protected from the class where performance is evaluated has clear precedent.
* [Etzion](https://etzion.net.technion.ac.il/files/2016/02/P18.pdf) uses directed disagreement counts for asymmetric errors. [Fawzi, Tabuada and Diggavi](https://arxiv.org/abs/1205.5073) relate sparse error correction to a twice-the-budget support condition. Counting the union of two sets of faults is standard. Our parameter is a continuous brightness ratio and the admissible neighbor shapes form a convex hull. The two directed counts operate at different scales. The candidate contribution is the sharp overlap threshold for this objective together with computable witnesses for both choices of protection.
* [Bernstein and Fernandez-Granda](https://arxiv.org/abs/1707.00808) recover point sources with outliers. Our guarantee is for a single upper functional, without separation or source localization. The continuous Gaussian calculation below uses a different measurement promise.

These comparisons narrow the claim. They do not establish priority. A prior result for the same multiplicative ambiguity under one-sided contamination of a positive cone could subsume either minimax theorem. Recheck generalized moment problems, optimal recovery and asymmetric error models before claiming a first result.

## What was tested

The [response protocol](RESPONSE_PROTOCOL.md) followed an unsuccessful detection test on [eleven new LCO sequences](SITE_PROTOCOL.md). On 33 real exposures with 137,612 peaks, the joint site rule flagged 4,470 labelled peaks at four deletions, versus 4,613 for upper limits alone. The 143 lost flags were abstentions. Test masks are algorithmic. Only 57 of 1,562 withheld repeated-source centers had a meaningful tightening with this rule under the stated criterion. The mathematical four-fault advantage is local to accurate caps near a bounded two-source reference. The proof uses a common set of erasures across paired and single-site tests. It restores linear excess through four faulty lower readings, followed by order two thirds at five and six, and a nonvanishing worst case from seven. This resolves the earlier four-fault question under the stated promise. The optimal order over all protective rules at five remains open. The [Lean checks](../formal/site_checked.json) for this rule cover the finite geometry and counting steps.

On 480 disjoint F606W tiles from the same 16 previously studied exposures, 26,038 of 210,160 selected peaks were marked. Under identical protection of the expanded 577,980-profile model, the pointwise program flagged 12,337 marked peaks against 11,436 for per-support geometric calibration and 10,944 for a single calibrated curvature. Each flagged one other peak. Every exposure contributed a positive gain. These comparisons measure the size of a guaranteed nesting effect. They do not demonstrate a better general detector. At a transferred width of 0.66688 pixels the Gaussian rule flagged 13,054 marked peaks, but it excluded 2,736 of 288,990 held-out expanded response profiles. The even-position pointwise rule also excluded 200 held-out profiles, reduced to 50 under the exploratory 0.025 log allowance. See [exposure controls](optical_full_controls.csv), [held-out profiles](optical_lp_equal.csv), [decision replay](optical_full_replay.csv) and [two examples](optical_full_examples.json).

## Two more filters

[Protocol and amendment](KWON_PROTOCOL.md) · [sample inventory](optical_kwon_samples.csv) · [per-frame counts](optical_kwon_science.csv) · [replay](optical_kwon_replay.csv) · [range digests](optical_kwon_prefix.json)

The [Kwon, Zhang and Bloom study](https://doi.org/10.3847/2515-5172/abf6c8) provides a [public test archive](https://doi.org/10.5281/zenodo.4295902). The [dataset loader](https://github.com/profjsb/deepCR/blob/master/deepCR/dataset.py) documents the science, cosmic-ray mask and ignore channels. We used the first 19 complete 64 MiB ranges. The transfer stalled, so we documented an availability amendment before scoring. Stop at F814W proposal 10092, visit 1, the first incomplete visit. Every retained frame had all tile IDs 1 through 210. The analysis used the specified IDs 3, 10, …, 206 without replacement. The prefix hashes are local integrity records. We did not verify the publisher's full-file MD5 or the final gzip checksum. This is a cross-filter check with possible sky overlap, not a representative sample of all ACS fields.

The two bands contributed 20 frames in seven visits, 600 tiles, 479,565 peaks and 79,426 marked centers. The common test used 273,780 and 486,720 response profiles respectively, all strictly positive. Both servicing eras were included. The F606W filter directions only seeded the search. Every direction was renormalized against the target band and every peak obtained a certificate. Replay verified both allowances for all 479,565 peaks. The numerical checks use 1e-12 tolerance on compatibility ratios. They are distinct from the rational proof of the F606W minimax factors.

| Rule | F435W marked / other | F814W marked / other |
|---|---:|---:|
| Calibrated Gaussian | 18,062 / 125 | 19,099 / 24 |
| Calibrated geometric | 18,750 / 131 | 20,010 / 25 |
| Pointwise | 19,877 / 146 | 21,351 / 25 |
| Pointwise with 0.025 log allowance | 19,643 / 140 | 20,557 / 25 |
| Transferred width | 19,043 / 144 | 20,119 / 25 |
| Mask-tuned scalar | 19,318 / 146 | 21,430 / 25 |

The pointwise gain over separate geometric supports was positive on all 20 frames, from 5 to 203 marked peaks. Of the 15 extra unmarked flags, 11 came from just one visit. The gains in marked fractions were 4.39 and 2.50 percentage points. There is no basis here for independent-pixel significance testing. The mask-tuned scalar used test labels to choose the most permissive common curvature at the same unmarked count. It is a retrospective challenge, unsuitable as a deployable calibration. It lost 559 marked peaks in F435W but gained 79 in F814W. It excluded 313 and 1,056 optical profiles. The transferred setting excluded 100 and 17. The data support a conditional claim about protected bounds. They do not establish general superiority over learned cosmic-ray detection, physical false-positive rates or the absolute brightness of a clipped star.

## How to reproduce

Use the repository's locked Python environment from its root, with assertions enabled. The download scripts use curl.exe on Windows. Local camera archives live under data and are omitted from version control. Run the original [LCO](OPTICAL_EXTERNAL.md) and [ACS](OPTICAL_ACS.md) data acquisition steps if needed. The response scripts retrieve the [STScI libraries](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/psf) and compare file hashes. The site checker uses Lean 4.19.0.

~~~powershell
New-Item -ItemType Directory -Force -Path data/response | Out-Null
python scripts/optical_site.py
python formal/check_site.py
python scripts/optical_site_fetch.py
python scripts/optical_site_lco.py
python scripts/optical_site_focus.py
python scripts/optical_acs_fetch.py
python scripts/optical_site_extract.py
python scripts/optical_response_minimax.py
python scripts/optical_response_minimax.py --score
python scripts/optical_response_witness.py
python scripts/optical_universal.py
python scripts/optical_universal_check.py
python scripts/optical_response_common.py
python scripts/optical_response_signed.py
python scripts/optical_response_exact.py
python scripts/optical_response_lp.py
python scripts/optical_response_replay.py
python scripts/optical_response_equal.py
python scripts/optical_response_full.py
python scripts/optical_response_full_check.py
python scripts/optical_response_controls.py
python scripts/optical_response_cases.py
python scripts/optical_kwon_fetch.py --prefix
python scripts/optical_kwon_extract.py --prefix
python scripts/optical_kwon_score.py
python scripts/optical_kwon_check.py
python scripts/optical_manuscript_check.py
~~~

For a short check without the science images, run the manuscript checker alone. It uses the saved CSVs and certificate summaries, checks the table cells and citation order, and does not recompute the original measurements. To reproduce all the exact optima from saved active sets run optical_response_exact.py with the response grids. It does not require science images or rerunning the solver. The two Kwon prefix commands reproduce the reported contiguous sample. To attempt the whole archive separately, use a new workspace copy and omit both prefix switches. The full download checks the Zenodo checksum before extraction. Full-archive results must be kept distinct from the paper's evidence.

## Next falsification test

Obtain aligned short and long exposures of the same stars with a per-exposure PSF and independent saturation and defect metadata. Calibrate uncertainty using other exposures. Determine how many short-exposure reference intervals a protected long-exposure bound excludes, stratified by brightness and saturation. Compare a common optical state across sources with unrestricted profile mixing. Report both unmarked warnings and missed labels under equal uncertainty assumptions. If matching the observed PSF variation eliminates the extra detections, narrow the claim to a finite-library ambiguity theorem.
