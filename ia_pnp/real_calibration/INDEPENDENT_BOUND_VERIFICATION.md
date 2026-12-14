# Independent audit of the LOROS ambiguity bounds

The audit reproduced all 24 saved lower witnesses using a separate Poisson log-PMF and Gaussian interval evaluator. It rechecked all 24 upper radii with an allowance of 0.00001 electrons and re-evaluated 153 stochastic-envelope checks. Each reported row covers a specified anchor, target range, pixel count and code depth. The inputs come from the pinned LOROS calibration release. [Calibration record](data/manifest.json) · [Lower checks](risk_study.json) · [Upper checks](upper_audit.json)

## Mathematical checks

1. **Likelihood.** Given electron count k, integrate the Gaussian over the ADC bin. Merge the endpoint tails into the rail codes and group native codes for the coarser readouts. The independent evaluator sums Poisson probabilities and Gaussian interval mass directly, using Gaussian survival differences in the right tail. The production evaluator uses a sparse conditional kernel and a mode-centered Poisson recurrence. Both are model calculations on the same measured calibration states.
2. **Witnesses.** For code laws p and q the squared Hellinger distance is 1−A, with A=Σ√(pq). For n independent pixels it is 1−Aⁿ. Each lower witness compares an attainable second intensity and two allowed sensor states. Holding the sensor state fixed in both worlds gives the known-sensor comparison. Applying the threshold at the joint-law level reproduces the recorded decisions.
3. **Finite-family exclusion.** For any fixed state, the distance traveled within a target interval is bounded by the Hellinger distance of the latent Poisson count laws. The unobserved Gaussian electronics and the ADC act as a fixed channel throughout this change in intensity. Their composition cannot increase distance. Subtracting this Poisson movement bound from the midpoint distance excludes a full interval. The independent audit uses the exact square-root differences in the two dark-adjusted Poisson means. A median event supplies a direct lower bound by data processing and eventually excludes the rest of each ray because the probability of that event varies monotonically with the scene signal.
4. **Continuous calibration envelope.** Couple all possible counts via one Poisson process and all read noise via a single standard normal variate. The lower envelope uses the largest gain in electrons per DN, smallest bias and smallest dark rate. On the negative half of the Gaussian use the largest read scale, and on its positive half use the smallest. Reverse these choices for the upper law. The ADC and code grouping preserve the ordering. For any positive increasing tilt t in the direction of scene separation, Cauchy–Schwarz gives A(p,q)≤√(Eₚt E_q[1/t]). Each factor is bounded by the appropriate envelope. A successful exclusion persists at more distant scene signals with the same tilt. The partition of gain into 16 cells controls the common-state case by permitting arbitrary bias, read noise and dark rate within each cell, a conservative relaxation.

## Numerical scope

Poisson tail probabilities are checked independently before renormalization. The two Gaussian routines truncate only far beyond the calibrated read scales. No ball arithmetic or directed rounding was used. All audit results therefore combine analytical inequalities with independently cross-checked floating-point evaluation. The continuous result uses a Cartesian enclosure of the four measured fits. Its endpoints describe the modeled class and do not supply a statistical confidence level for unknown cameras. The original radii remain the recorded experiment. The independent reproduction uses the stated outward allowance on the upper endpoints.

Reproduce from the workspace root with the project's Python environment.

```text
python ia_pnp/real_calibration/risk_study.py
python ia_pnp/real_calibration/audit_upper.py
```
