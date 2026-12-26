# Full-grid and new instrument checks

**Amendment after the six planned results.** F475W and F625W were absent from the STScI standard UVIS index and returned HTTP 404. Keep the six available planned bands separate. Evaluate every remaining standard UVIS library listed at the same source except previously explored F606W. These are F225W, F390W, F467M and F850L. Add a geometric control using the identical spatial and symmetry set. Also test a retrospective convex extension of the original even-calibrated bank, including every known failure and reporting all misses. These additions are exploratory. No tuning of the original 424 directions.

Written before scoring the unrestricted full-grid comparison or new WFC3 filters. This is a local analysis plan, without external registration.

## Data and split

Use all 38 F606W ACS focus planes with the existing even/odd spatial split. Score the unrestricted guarded LP on every odd-position profile. The original 200 profiles are a known subset. Reuse the same 424 directions without adaptation. ACS is development data.

For WFC3/UVIS request the standard 56-position products F275W, F336W, F438W, F475W, F555W, F625W, F775W and F814W. Record unavailable products and invalid profiles. The earlier F606W product is excluded. Take the central 101 by 101 samples, 4 times oversampled. Use all 169 integer subpixel offsets from -6 through 6 along each axis and the original eight neighboring samples. Only finite, strictly positive response vectors qualify. Withhold odd zero-based detector positions. No new filter selection. Recalibrate each band using its own even positions with a single plane, independently minimizing each neighbor at fixed offset over positions, followed by the eight square symmetries. This tests transfer of the directions and rule, not transfer of numerical calibration constants.

## Comparisons

The primary comparison uses normalized centers of one. Count underestimates by the unrestricted LP and the restricted bank on the same guard. Record minimum, number of positions with misses and total profiles. Keep a bank with even-node normalization alone and the full uniform correction as controls. Compare the median bank bound against the unit center to expose conservatism. Compute a worst-case safety factor separately as a diagnostic only. No response grid supplies independent truth for a saturated charge. Do not pool related positions for significance testing.

## Numerical checks

Primal feasible mixtures give certificates of passing. A filter satisfying all optical inequalities and returning less than one certifies a miss. Recheck both sides of every failing LP. Count unresolved cases separately with a numerical tolerance of 1e-8. Classify blocks by monotonicity when the componentwise minimum has a feasible mixture of mass at least one. Otherwise split recursively to singletons. The method is deterministic. Keep all outcomes regardless of direction.
