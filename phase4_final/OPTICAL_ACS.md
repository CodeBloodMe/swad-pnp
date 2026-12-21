# Hubble ACS/WFC transfer test

We used the [released deepCR F606W archive](https://github.com/kmzzhang/deepCR-paper/tree/264fc21341d0ea0afa7075ed4d0429459c8863c1/paper/data) at revision 264fc21341d0ea0afa7075ed4d0429459c8863c1. These are new observations for this study. ACS/WFC is a different detector from the earlier WFC3 response library, on the same telescope. The archive keys are 10775_07, 10775_08, 13671_44 and 10190_28. Table 1 of the [original article preprint](https://arxiv.org/pdf/1907.09500) marks 10775 visits 06 and 09 as test visits. We retain the archive identifiers and do not infer any original training split from them. No network was trained or evaluated.

## Sampling and labels

The [protocol](ACS_PROTOCOL.md) was recorded before scoring. We took ten 256 by 256 crops per exposure at indices 0, 21, ..., 189 for all 16 exposures. We processed the original single-exposure inputs without stacked images or augmentation. Every sample in the window had to be finite, below 70,000 electrons and outside the bad mask. The read allowance of five electrons was a working setting. The transferred width is a stress test. It does not calibrate ACS optics.

There were 8,760 CR-labelled and 62,362 unmarked local peaks. Counts describe agreement with the archive's masks conditional on selection. Unmarked peaks may contain unlabelled events. This evaluation does not measure genuine clipped-star discrimination, fixed defects, image repair or the mathematical worst-case rate.

## Results at the transferred width of 0.66688 pixels

| Rule | Labelled flags | Unmarked flags | Labelled skips |
|---|---:|---:|---:|
| Upper only | 4,375 | 0 | 0 |
| B3 | 4,364 | 0 | 11 |
| B4 | 4,374 | 0 | 1 |
| B5 | 4,375 | 0 | 0 |
| Axial mean | 8,407 | 17,455 | 0 |
| Neighbor median | 8,578 | 34,683 | 0 |

No paired rule recovered a labelled peak beyond caps alone at this width. Increasing the budget from three to four recovered ten labelled peaks by reducing abstentions. At 0.5 and 0.8 pixels the four-deletion rule flagged 1,169 and 6,118 labelled peaks with zero and 506 unmarked flags. The sensitivity range is much larger than the change from allowing a fourth deletion. No width was chosen from the outcomes.

| Archive field | Exposures | CR labels | B4 labelled flags | Unmarked peaks |
|---|---:|---:|---:|---:|
| 10190_28 | 4 | 3,200 | 823 | 53,569 |
| 10775_07 | 4 | 914 | 738 | 2,119 |
| 10775_08 | 5 | 3,561 | 1,998 | 5,662 |
| 13671_44 | 3 | 1,085 | 815 | 1,012 |

The galaxy field dominates the unmarked denominator. The four fields differ substantially in brightness and scene structure. Repeated visits and peaks are correlated. No independent-pixel significance test was used.

## Reproduction

Use the locked Python 3.12 project environment on Windows. The 15 input segments occupy about 1.4 GB. The fetcher verifies the Git blob identities at the pinned commit. The streaming reader checks SHA-256 hashes and samples the compressed protocol-3 numeric records without keeping the full 7 GB member in memory. Use only the specified verified archive. Raw observations are excluded from Git.

~~~powershell
uv run --frozen python scripts/optical_acs_fetch.py
uv run --frozen python scripts/optical_acs.py
uv run --frozen python scripts/optical_sharp_four.py
uv run --frozen python scripts/optical_acs_check.py
uv run --frozen python scripts/optical_manuscript_check.py
~~~

[Archive hashes](optical_acs_manifest.json) · [Exposure rows](optical_acs.csv) · [Field counts](optical_acs_fields.csv) · [Width comparison](optical_acs_totals.csv) · [Audit and rate estimates](optical_acs_check.json)
