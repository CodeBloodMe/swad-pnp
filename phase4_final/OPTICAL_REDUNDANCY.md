# How much precision survives faulty lower measurements?

**Recommendation — revise as an optical bounds paper.** The strongest candidate is a separation between two computable bounds on identical data. Priority remains unconfirmed. Neither a general detector advantage nor robustness to arbitrary replacement of both endpoints follows.

## Follow-up on the budget

The [formal supplement](../formal/README.md) and Section VI extend the analysis. Seven is the largest number of disjoint same-sign midpoint pairs guaranteed uniformly by this construction. A reliable side of a surviving pair suffices for a weaker four-fault consistency guarantee. The five-deletion counterexample prevents a vanishing worst-case bound for that rule. These results concern the specified paired test. The paired four-fault exponent is now sharp. Optimality among all tests remains unresolved.

The [written proof](../submission/final/optical_redundancy.tex) uses a reference cosh(t u₁ + u₂), endpoint error δ=t³ and one weakened side in each of the three height-two groups. Four distinct height-one groups can be discarded. For the remaining co-oriented tests, near-cancellation forces the coefficient of the center to shrink to order t plus the square root of the residual energy. The mandatory diagonal slack t³ then protects a trial increment of order t². Opposite projections have the same lower bound from the odd component of the square alone. This matches the earlier upper estimate.

[Eight scales](optical_sharp_four.csv) gave log slopes 0.99990 and 0.67000 at budgets three and four using the same three faulty sites. The supremum is over at most four faulty sites. Altering another lower endpoint inside a deleted group does not change the construction. The real three-budget theorem is checked in Lean. The four-budget lower example is a paper proof.

## Three issues addressed

1. The old precision theorem required every interval to be reliable before deleting one. The [new proof](../submission/final/optical_redundancy.tex) allows genuinely unreliable lower endpoints. Upper limits must remain valid for protection and close to the two-atom reference for precision. A large positive write can violate the latter condition even if it preserves the former.
2. Widths adapted to the same scene do not establish that an optical model is valid. We checked local response inequalities directly on a separate empirical instrument library and scored new exposures with the width fixed on a companion frame. Neither licenses a universal ground-based width.
3. Stronger inequalities may detect fewer real transients through abstention. The [protocol](REDUNDANCY_PROTOCOL.md) specifies exposure selection, the fallback, simple competitors and inspection budgets. The paired rule and four-vector library check are later exploratory additions. This is an internal protocol, not an externally timestamped preregistration.

## Mathematical result and attempted falsification

The target is an upper endpoint for the missing optical intensity. The reference is a bounded-slope normalized sum of two exponentials. The admissible optical lift can be a larger positive mixture. Delta bounds the distance of all caps and all reliable lower limits from the reference. It is measured in lifted coordinates relative to the true center. It is not known from a noisy patch.

| Window and rule | Fault budget | Worst excess |
|---|---:|---|
| 3 by 3, single lower site per square | 1 | Can stay positive even at zero error |
| 5 by 5, single lower site per square | 1 or 2 | Linear |
| 5 by 5, single lower site per square | 3 | Two-thirds power |
| 5 by 5, opposite lower pairs | 1 through 3 | Linear |
| 5 by 5, opposite lower pairs | 4 | Two-thirds power |
| 5 by 5, opposite lower pairs | 5 | May stay strictly positive |

A bad lower endpoint can remove information. The deletion allowance can remove another accurate endpoint. The single-site proof constructs six uniformly conditioned sites and a seventh with deteriorating conditioning. A matching family suppresses three sites and lets deletion remove their reflections. This disproves a uniform linear rate for the original three-deletion rule. The opposing-pair construction supplies seven disjoint pairs with controlled signs, enough to keep a square touching the reference for any three faulty readings and three discarded pairs. The matching family is therefore **not** a lower bound for all methods. No claim of optimality of the budget or of the best constant is made.

- [Single-site check](optical_redundancy_check.json) and [rates](optical_redundancy_rates.csv) compare explicit deletion on 96 random patches to order statistics. Slopes were 1.00072, 1.00143 and 0.66751 on the five smallest errors. Each budget was tested on the same 4,096 random two-atom patches with suppressed and raised lower limits. The raised stress values can exceed their own caps.
- [Paired check](optical_paired_check.json) and [rates](optical_paired_rates.csv) give 0.99988 for the three-fault construction. The paired ceiling is computed by bisection for these rates. On 1,024 two-atom patches with three altered lower limits the test separated 1 from 1.000001. The normalized matrix tolerance is 1e-12. These are floating-point checks, not machine-certified proofs.
- Both rules use the same full upper-only ceiling. With unbounded caps the implementation skips tests requiring an infinite cap. At a trial center the paired rule counts distinct opposite lower pairs containing a failing matrix. Too many failures at zero force abstention. Otherwise too many at the measured lower limit, or failure of the upper-only condition, flags the peak.

## Priority assessment

The search covered positive Gaussian super-resolution, missing moments, sparse outliers and interpolation errors, redundant measurements, copositivity, and local PSF tests. We compared the object being estimated, admissible faults, sampling geometry and strength of the guarantee.

| Original source | Overlap and boundary |
|---|---|
| [Eftekhari, Bendory and Tang](https://arxiv.org/abs/1805.09513) and [Kurmanbek and Robeva](https://arxiv.org/abs/2210.09979) | Positive image super-resolution and stability. Separation-free recovery alone is not new. Here only a center upper endpoint is estimated under one-sided faults. |
| [Bernstein and Fernandez-Granda, Sec. 2.4](https://arxiv.org/pdf/1707.00808) | Sparse outliers under Gaussian sampling with spacing and clean sample conditions. Their target is recovery of spikes and corruptions. Our alternatives can have arbitrary positive support and our precision result uses a nearby two-atom reference. |
| [Kaltofen and Yang](https://arxiv.org/abs/1912.05719) | Sparse interpolation from erroneous evaluations uses redundancy and exact arithmetic. This is different from a uniform noisy endpoint bound for a fixed square. |
| [Zalar](https://arxiv.org/abs/2007.11846) | Missing univariate moments and representing measures. Matrix completion and missing-sample feasibility are established topics. |
| [Fawzi, Tabuada and Diggavi, Prop. 2](https://arxiv.org/pdf/1205.5073) | The cost of twice the fault budget in redundant measurements is classical. The work here is finding well-conditioned sites and constructing a matching bad case. |
| [Castano, Paksoy and Zhang](https://arxiv.org/abs/1407.2800) and [Kaplan](https://doi.org/10.1016/S0024-3795(00)00138-5) | Neither the three-vector correlation bound nor the copositivity test is new. Squaring exponential sums, the Schur product argument and weighted geometric mean concavity are standard. |
| [Rhoads](https://arxiv.org/abs/astro-ph/0002041) and [van Dokkum](https://arxiv.org/abs/astro-ph/0108003) | Sharpness and optical spread are established ways to screen transients. This work cannot claim the principle or general empirical superiority. |

**Ranking.** First, the proved rate separation for two rules under three lower faults. Second, exactness and stability for the asymmetric five-neighbor fragment. Third, empirical response compatibility as an operational calibration check. The third is predominantly an application of established inequalities. The first two remain candidates pending specialist review of related results on signed exponential certificates and multivariate moment completion. An equivalent restricted-support theorem under a change of variables would weaken priority. No universal lower bound or claim of being first is warranted.

## Empirical optics

The [STScI WFC3/UVIS F606W library](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/psf) supplies 56 response locations. All 896 native-spacing core stamps were positive at the tested quarter-pixel phases. We split by detector position, not phase. Each stamp was divided by its central value. The source hash is checked before parsing the primary FITS array.

| Sufficient checks | Equivalent width in pixels | Held-out failures out of 448 |
|---|---:|---:|
| 380 upper supports | 0.67130 | 0 |
| Add 104 ordered three-vector matrices | 0.66828 | 0 |
| Add four-vector matrices | 0.66688 | 0 |

See [per-stamp minima](optical_library.csv), [flags](optical_library_summary.json), [four-vector estimates](optical_paired_library.csv) and [split results](optical_paired_library.json). The upper fit alone allowed a two-deletion false exclusion on one calibration stamp. The three-vector fit failed the stronger matrix requirement on two calibration stamps without a three-pair flag. The PSD requirements are sufficient, not necessary for passing the decision. The held-out data show no advantage among settings. All positions share library construction. A positive sum is protected only when each contributing local response is included in the compatible cone. Unseen phases, remote wings and other instruments are outside this check.

## New ground-based exposures

The [Cosmic-CoNN paper](https://arxiv.org/abs/2106.14922) and [LCO archive](https://doi.org/10.5281/zenodo.5034763) document the temporal proxy masks. We used the first qualifying masked sequence per one-metre site by filename. Each contains three exposures. The first provided the width, and the other two were scored. The scientific images are separate, but the masks and repeated-source checks use companion exposures. Earlier LCO tests involved 0.4 and 2 metre instruments. The new data extend telescope coverage within the same archive.

| Site | Accepted / tried | Reference in pixels | Labelled peaks | One | Two | Three | Paired three |
|---|---:|---:|---:|---:|---:|---:|---:|
| COJ | 1 / 272 | 2.722 header | 269 | 176 | 199 | 231 | 253 |
| CPT | 249 / 300 | 1.995 fit | 463 | 305 | 375 | 423 | 445 |
| ELP | 7 / 145 | 2.057 header | 947 | 587 | 726 | 824 | 888 |
| LSC | 177 / 272 | 1.868 fit | 533 | 360 | 425 | 478 | 507 |

The two-deletion gain over one was 23, 70, 139 and 65 by sequence at the primary 0.8 fraction. The pooled gain of 297 here happens to equal the 297 losses in the older 21-image frame-wide test. They involve different cameras, intervals and contrasts. These are four clustered comparisons. No independent-pixel significance test is justified.

| Fixed decisions at 0.8 | CR flags / 2,212 | Repeated warnings / 30,149 | Unmarked flags / 7,934 | CR abstentions |
|---|---:|---:|---:|---:|
| Upper only | 2,180 | 292 | 1 | 0 |
| One lower fault | 1,428 | 65 | 1 | 752 |
| Two | 1,725 | 107 | 1 | 455 |
| Three | 1,956 | 147 | 1 | 224 |
| Three opposite pairs, exploratory | 2,093 | 185 | 1 | 87 |
| Two with upper fallback | 2,180 | 293 | 1 | 0 |
| Axial | 2,161 | 510 | 5 | 0 |
| Median | 2,209 | 1,912 | 5 | 0 |
| L.A.Cosmic | 2,199 | 207 | 218 | 0 |

Relative to three single-site deletions the paired rule gained 137 CR labels and lost none. It flagged 38 more repeated peaks. The change in how contradictions are grouped can itself change the decision. This does not isolate a causal effect of the stability exponent. No repeated proxy reached the header saturation value. These masks cannot establish genuine saturated-star discrimination, hot-pixel sensitivity or a false-alarm rate.

At 50 and 100 inspections per exposure the axial ratio found 327 and 670 labels, versus 325 and 664 for one deletion and 319 and 667 for two. The paired rule was an additional fixed-decision check only. For the two-deletion rule, the 0.6 and 1.0 fractions yielded 1,811 and 1,619 labelled flags. For upper-only the corresponding counts were 2,106 and 2,196. Width sensitivity is material. The simple baseline is hard to beat.

[Accepted fits](optical_new_camera_stars.csv) · [Exposure rows with SHA-256](optical_new_camera.csv) · [Totals and sensitivity](optical_new_camera_totals.csv) · [Paired comparison](optical_paired_camera.csv) · [Paired totals](optical_paired_totals.csv)

## Reproduction

Use the locked Python 3.12 environment at the project root on Windows. The fetch script uses curl.exe and range reads of the LCO ZIP. Raw files and intermediate caches stay outside Git. For a fresh reanalysis use an empty data/lco/one_metre cache. The camera script reuses completed per-site CSVs when present. The paired script reads these to match the original width and denominators. The final two checks need only the tracked tables, metadata and manuscript.

~~~powershell
uv run --frozen python scripts/optical_redundancy.py
uv run --frozen python scripts/optical_external_fetch.py
uv run --frozen python scripts/optical_library.py
uv run --frozen python scripts/optical_paired.py
uv run --frozen python scripts/optical_paired_library.py
uv run --frozen python scripts/optical_new_camera.py
uv run --frozen python scripts/optical_paired_camera.py
uv run --frozen python scripts/optical_external_check.py
uv run --frozen python scripts/optical_manuscript_check.py
~~~

**Remaining decisive test.** Obtain same-camera response stamps spanning phase and field position, with dark-confirmed defective sites and short-exposure controls for genuinely clipped close pairs. Evaluate the width and endpoint assumptions separately from the number of detections. A result based only on the current proxy counts would not justify a superiority claim.

## Directional budgets and positive shifts

Run `python scripts/optical_direction.py`. The script uses 26 matrices in ten disjoint lower groups. Within each group a fixed trial center requires zero, one or two endpoint suppressions to pass. Taking the cheapest releases among the failed groups is exact for this mask family because the caps are fixed and lower pairs do not overlap. The independent check enumerates stationary points on simplex faces using a negativity threshold of 1e-11, against the normalized sphere eigenvalue test at 1e-12. Both use floating point and the same offset list.

- [Direction](optical_direction.csv) gives 64 budget rows from eight parameter settings and four local masks. Costs exceeding the budget are diagnostics only. Near a tie, t = 1/8 admits the probe even at zero deletions. At t from 1/32 through 1/512, budget four requires three suppressions. The separated example requires six at budget four, outside its four-site allowance.
- [Loose caps](optical_loose_caps.csv) raises both endpoints by one at all four noncentral vertical sites. Two groups reject at all nine positive trial excesses. The proof gives a positive gap by compactness. The specific 1/64 probe here is numerical.
- [Exposure sensitivity](optical_acs_sensitivity.csv) derives net changes from the [original ACS counts](optical_acs.csv). Each exposure receives equal weight in the median. These are net fractions of labelled peaks, not per-peak transitions, and exposures share fields. No raw frames were reprocessed.
