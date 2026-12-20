# Current research status

The [eleven-page paper](submission/final/optical_limits.pdf) studies which bright pixels are consistent with local optical measurements. **Revise as a theory paper.** The leading result is a sharp change in the stability of the one-deletion rule with window size. Priority remains open and general detector superiority is unsupported.

## Stability under measurement uncertainty

- [Theory, validation and priority assessment](phase4_final/OPTICAL_STABILITY.md) cover shot and read noise, clipping, square pixel integration, uncertain blur and the conditions for simultaneous coverage. The [proof](submission/final/optical_stability.tex) includes a counterexample to interpreting the result as a universal limitation of small windows.
- The deterministic test produced log-log slopes 0.66734 and 1.00056. Integrated simulations included 24,576 noisy patches. Real camera sensitivity tests reused all 23 Andor and LCO exposures. The [paired checks](scripts/optical_stability_check.py) passed on 2,680 rows.
- At the frame-wide 80% aperture-adjusted floor the 5 by 5 Gram rule detected 1,436 of 2,910 labelled LCO peaks versus 1,733 for upper limits alone. It lost 297 through abstention. There were no additional Andor hits. The camera settings are sensitivity scenarios.
- Next, establish what precision is possible if a lower limit is actually wrong and its identity is unknown. Test on new close pairs with an independently measured optical response, bracketed exposures and dark frames. The current camera panels have already been examined.

## Independent camera validation and fixed-width analysis

- The [research report](phase4_final/OPTICAL_EXTERNAL.md) links the frozen protocol, primary literature, measurements and reproduction commands. The [paired totals](phase4_final/optical_lco_summary.json) cover all 21 exposures in seven selected sequences.
- Of 2,910 labelled transient peaks, upper limits detected 2,153 and one deletion detected 1,701. All 452 lost peaks had multiple neighboring cosmic-ray labels. The test has only three saturated repeat-source peaks. It does not replace a new independent hot-pixel and clipping study.
- The fixed-width theorem was checked on 210 extremal cases and 4,401 retained random scenes. Only one exact random scene allowed white under upper limits. The theorem is specific to point samples and two generating spots at the assumed width floor.
- The stability extension is complete under the assumptions above. Avoid using the LCO labels to tune thresholds.

## Previous analyses
- [Lower limits and full-frame tests](phase4_final/OPTICAL_LOWER.md) cover 1,352 witness checks, 112 separation cases, noise and neighbor corruption simulations, and eight frames with 70,387,712 interior readings.
- Allowing one unreliable lower limit gained eight detections in 44,903 injected trials on captured neighborhoods and none at mapped defects. At 1,000 inspections per frame, a simple axial mean ratio recovered more reference hits than the full upper bound on both cameras.
- The next test needs independent, calibrated observations of overlapping sources with dithered short and long exposures and separate dark frames. Freeze the width and noise allowances before scoring. Retain the theoretical scope if the new bound adds no confirmed detections at matched optical rejection rates.

## Earlier evidence

- [Controlled simulation](phase4_final/optical_intervals.json) and [width uncertainty](phase4_final/optical_width_refined.json) quantify the loss of guaranteed detections.
- [Smartphone RAW](phase4_final/OPTICAL_CAMERA.md) uses native proxies and injected defects.
- [Andor CCD](phase4_final/OPTICAL_CCD.md) identifies 4,054 persistent dark-current sites.
- [Stellina](phase4_final/OPTICAL_M45.md) covers 25 star tracks and 1,459 fixed bright sites. The phase-specific analysis supersedes the initial global saturation cutoff.
- [High-contrast evaluation](phase4_final/OPTICAL_HIGH.md) found nine additional detections over two-point supports on one previously studied Andor exposure. No decision advantage appeared on the three new fields. The gap and conditional endpoint passed 4,560 and 512 LP checks respectively.

The evidence supports conditional mathematical bounds. Broad superiority and restoration accuracy remain unproven.
