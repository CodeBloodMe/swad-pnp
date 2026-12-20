# M45 saturation and fixed-site challenge

Data from Parisot, Hitzelberger, Bruneau, Krebs, Destruel and Vandame, [MILAN Sky Survey](https://www.sciencedirect.com/science/article/pii/S2352340923002524), Data in Brief 48 (2023), 109133. The [November archive](https://zenodo.org/records/7399412) carries CC BY-NC-ND 4.0. The repository supplies research code, counts and numerical measurements. Source FITS images stay local. All processing uses one Stellina device, Sony IMX178, ten-second integrations and gain setting 200. The Andor study is the independent camera.

## Reproduce from the project root

Use Python 3.12 with NumPy, SciPy, Pillow and Astro-SCRAPPY 1.3.0. The executed environment used Astropy 8.0.3. The download scripts need curl with HTTP byte ranges. A virtual environment with these packages is sufficient. The scripts can also import the optional local data/second/deps directory.

~~~powershell
python scripts/optical_m45_fetch.py
python scripts/optical_m45.py
python scripts/optical_m45_compare.py
python scripts/optical_m45_crossfield.py
python scripts/optical_m45_orientation.py
python scripts/optical_m45_radius.py
python scripts/optical_m45_isolated.py
python scripts/optical_m45_cr.py
python scripts/optical_pairs_check.py
python scripts/optical_m45_check.py
~~~

## Labels and calibration

- Archive member indexes 1, 13, 26, 39, 52 and 65 from M45 define reference positions and operating points. Indexes 78, 91, 104, 117, 130 and 147 are for evaluation. ZIP CRC verified per member. A 16-pixel margin is excluded. We examined frame statistics during development, so these are exploratory splits.
- A positive site reached at least 10,000 in all six reference exposures. Stellar centroids moved relative to the detector. Ten-thousand is a selection threshold for strong defects. No estimate of sensitivity to faint defects follows. Each positive is scored even if its test value falls below threshold. The stable top subset reached its phase plateau in every reference.
- NGC1342 and M77 supply two independent pointings on other dates, same device. We compared unrotated coordinates first. NGC1342 used RGGB, opposite to M45 BGGR. Applying a 180-degree rotation to the RGGB files aligned the detector pattern. M77 used BGGR. The alternative coordinates shifted 71 columns served as a control. No matching dark exposure was available here. Persistence demonstrates a fixed bright signal, with thermal and electronic causes unresolved.
- Reference tracks use 8-connected components above 20,000 with more than 20 sites. Translations are estimated from displacement voting followed by median refinement. Tracks appearing in at least five reference frames are retained. We attribute top-code samples within 16 detector pixels of a shifted reference position to that source after removing persistent sites. This radius can include chance alignments. A 4-pixel test and isolated-sample subset check this vulnerability. Unassigned saturated samples remain unlabeled. Frame 147 supplied no stellar controls. The repeated star and defect locations are dependent.
- In the first pass a global cutoff missed green saturation. Observed repeated plateaus give 65534 for red/blue and 65528 for green. The four phases are analyzed individually. Values refer to recorded clipping and may include camera processing. The physical full-well capacity is unknown.
- The first Andor profile criterion accepted only one M45 fit. For the more coarsely sampled Bayer phases we used at least four samples above 15% of peak contrast, a 13 by 13 fit and normalized RMS under 0.04. The fifth percentile of 125 fitted minor-axis widths on the first reference frame gives 0.568818 same-phase spacings. The error allowance is five times 1.4826 times the phase median absolute deviation. This is an empirical sensitivity setting. It supplies no uniform statistical coverage.

## Comparators

[Astro-SCRAPPY](https://astroscrappy.readthedocs.io/en/latest/api/astroscrappy.detect_cosmics.html) implements the [L.A.Cosmic algorithm](https://arxiv.org/abs/astro-ph/0108003). We use four iterations, nominal unit gain, phase MAD-based noise, phase saturation level and default median fine structure. The additional convolution mode uses Gaussian FWHM 2.35482 times the measured width. This algorithm targets cosmic rays. Performance here concerns transfer to persistent sites. The gain setting does not give an electrons-per-code conversion.

Fixed opposite pairs use 12 symmetric pairs. Direction compares the center lower edge against the smallest opposite maximum in the inner ring. The median uses neighboring upper caps. Reference-calibrated scores use the maximum over reference stellar samples, with strict greater-than decisions. Pair precision uses all two-point barycentric supports, including unequal distances. Gaussian and axial neighbor mean ratios use recorded values plus the error allowance, treating clipped values as finite. They are empirical controls without a universal protection guarantee.

## Findings and limits

[Fixed and calibrated scores](optical_m45_comparison.json) · [consistency checks](optical_m45_checks.json) · [cross-field checks](optical_m45_orientation.json) · [radius audit](optical_m45_radius.json) · [isolated peaks](optical_m45_isolated.json) · [proof checks](optical_pairs_check.json).

The full optical rule and the symmetric-pair rule made identical decisions on all 14,648 rows. The sharp sufficient condition applies to 8,742 of 8,754 persistent-site readings. The theorem concerns the zero-deletion one-sided envelope. It does not transfer automatically to the truncated LP. The comparison script verifies the threshold expression and the independent LP test optimizes the worst gap over every basic support at and just beyond the boundary. At unit precision, log contrast 2/3 gave zero worst gap and 2/3 + 0.01 gave 0.005.

| Test group | Count | Optical flags | Median L.A.Cosmic flags |
|---|---:|---:|---:|
| Persistent bright observations | 8754 | 7390 | 8743 |
| At 22 stable reference sites | 132 | 132 | 131 |
| At plateau in test across 23 persistent sites | 132 | 131 | 130 |
| Stellar samples on 25 tracks | 5894 | 0 | 39 |
| Within four detector pixels | 2700 | 0 | 39 |

Subgroups overlap. Exactly 131 readings are in both 132-row subsets. The aperture audit found 29 isolated same-phase stellar samples, of which median L.A.Cosmic flagged 12. The convolution variant caught one persistent reading with no stellar flags. Using the reference maximum threshold, the axial mean ratio caught 8,746 and flagged seven stellar readings, versus 8,533 and nine for optical precision. Performance is sensitive to both blur assumptions and the comparison operating point.

**Decision — REVISE.** The sharp regime of pair sufficiency is a candidate analytic contribution. Its priority remains open. The established ideas include Gaussian semiconvexity, linear programming with violations, PSF-based sharpness and Laplacian detection. We found no experimental advantage of enumerating triangles here. The next discriminating test should target physically verified highlights and nearby defects against strongly varying backgrounds outside the proved regime. Report both unconditional and contrast-stratified performance. A new dataset should be fixed before inspecting its results.
