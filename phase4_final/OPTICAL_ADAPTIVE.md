# Adaptive optical decision study

## What is estimated

The critical precision is the maximum normalized log deficit over 380 barycentric supports. At a given positive precision, a strict exceedance is equivalent to rejection by the existing upper-only ceiling. The reported width is an operating point. Many combinations of the true blur, source profile, response drift and endpoint slack can give the same score.

[The paper](../submission/final/optical_adaptive.tex) derives both guards. An externally justified precision ceiling protects the assumed optical class. The statistical safeguard instead limits the fraction of unmarked evaluation peaks flagged within a fixed audit population. It requires masks for calibration. Neither validates the camera's actual PSF or the correctness of the pipeline masks. The two safeguards can be combined by taking the larger precision. The real-data experiment does not assume a certified ACS width.

## Reproduction

Run from the project root in the locked Python environment. Use the existing [ACS acquisition instructions](OPTICAL_ACS.md) and the verified WFC3 file at data/response/wfc3.fits. ACS extraction verifies each original archive chunk using the existing manifest. Derived arrays in data/acs/adaptive are local caches. They contain tile, row, column, mask, center and 24 neighbor readings. They can be regenerated.

```
python scripts/optical_adaptive_check.py
python scripts/optical_adaptive_library.py
python scripts/optical_adaptive_extract.py
python scripts/optical_adaptive.py
python scripts/optical_adaptive_pool.py
python scripts/optical_adaptive_oracle.py
python scripts/optical_manuscript_check.py
```

The first check matched 2,560 direct envelope decisions and 715 exhaustive order-statistic tails. For fixed total/control counts (500,400), (2000,1500), (3200,3000) the unconditional breach probability upper estimates from binomial averaging were below 4e-17, below 4e-17 and 0.000581. In the first two cases conservative ranks often make the rule silent. These are numerical checks of the analytic proof. Hypergeometric probabilities use SciPy floating point. The new results have no Lean formalization.

## Evidence

- [Measured response guard](optical_adaptive_library.csv) uses the same 28 held-out WFC3 grid positions as before. For each odd position we pool the 16 phases of each adjacent even position. The hull column counts profiles satisfying the sufficient mixture inequality at numerical tolerance 1e-10. Covered is the simpler single-template check. Violations count all rejected profiles, using tolerance 1e-12. At log allowance 0.025, 272/448 met the hull check and zero were rejected. The allowances are a sensitivity sweep, not inferred physical tolerances.
- [Exposure settings](optical_adaptive.csv) use indices 1,8,...,204 from each ACS exposure, separate from indices 0,21,...,189. The archive, exposure identities and peak definition are unchanged. The split uses NumPy default_rng with entropy [72196, numeric field ID, exposure index] and a binary draw per peak. Only unmarked calibration scores choose the width. Labels do not enter score extraction. Every method uses the same evaluation peaks. Width and precision columns report the exposure calibration even for baselines. Zero rank gives infinite precision and a no-flag decision. The guarded comparator treats the transferred 0.66688 as a hypothetical floor.
- [Field and global estimates](optical_adaptive_pool.csv) were added after six exposure calibrations returned zero rank. The 1% budget uses a separate 5% family risk for each fixed partition and score, divided by the number of groups. Results are exploratory. Reporting the best of multiple partitions does not inherit simultaneous confidence. Counts of masks are neither physical ground truth nor independent trials.
- [Retrospective comparators](optical_adaptive_oracle.csv) choose the lowest common or field-specific threshold using evaluation outcomes, only after calibration. The strict score test makes the maximum field cutoff necessary and sufficient for a common width. Under per-field constraints a common width used just 65 warnings. Field calibration used 781. At the single global level the archive setting detected 9,238 and exceeded the field limit in two fields. The field benefit is specific to local constraints.
- [Exposure repeats](optical_adaptive_splits.csv), [pooling repeats](optical_adaptive_pool_splits.csv) and [common-width repeats](optical_adaptive_oracle_splits.csv) use entropy [72197, split, numeric field ID, exposure index] for splits 0 through 99. Pooling seed -1 denotes the primary split. The 99 compliant field repeats had median gain 1,494. The remaining split breached at least one field budget. The repeats reuse a finite archive, with shared scenes and potentially overlapping neighborhoods.

The finite population order-statistic law is standard. See [O'Neill (2025)](https://doi.org/10.1007/s44199-025-00125-y). The current contribution combines the optical precision score, a response perturbation guard and an audit that does not require knowing the evaluation control count. No priority claim is made. Next freeze the field protocol and evaluate it on new cameras with calibration masks that would actually be available at deployment.
