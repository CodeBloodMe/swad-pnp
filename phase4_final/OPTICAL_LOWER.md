# What do lower limits add to a white-pixel test?

**Decision — revise.** A camera reading at the white code could be an optical highlight. The question is whether any nonnegative mixture of Gaussian spots with a specified minimum width can explain it. A bound below the lowest intensity consistent with white rules out that explanation under the stated assumptions. It does not establish a particular defect mechanism.

## Mathematical claim

The [proof and construction](../submission/final/optical_lower.tex) give the exact maximum center intensity for four upper limits and one lower limit at five specified offsets. At most two physical Gaussian spots attain it. This result applies to one set of five constraints. Combining 104 overlapping sets on a 5 by 5 patch gives a necessary test. The separate optimizers need not explain the whole patch together.

Two reflected sets can certify the same center with different lower sites. In the constructed family the upper-only optimum exceeds the true center by a factor of cosh(a), while either reflected test attains the true center. The gap grows as the allowed spot width shrinks. At 12 bits, a = 0.5, true center 0.9 and additional tolerance 0.001, the upper-only ceiling is 1.019565. The ceiling after allowing one unreliable lower site is 0.937388, below the white threshold of 0.998878. See [numerical cases](optical_separation.csv).

The angle inequality is established in [Castano, Paksoy and Zhang](https://arxiv.org/pdf/1407.2800). Related foundations include [Gaussian mixture moment problems](https://arxiv.org/abs/1804.07058) and [generalized Prony reconstruction](https://num.math.uni-goettingen.de/plonka/pdfs/general-Prony-revised-sw.pdf). The physical attainment argument and separation under these particular observations are the claims to check for priority. The general inequalities are standard.

## Experiments

Follow the [lower-limit protocol](LOWER_LIMIT_PROTOCOL.md) and [frame protocol](FULL_FRAME_PROTOCOL.md). After the camera and high-contrast steps in the [project instructions](../README.md), run from the project root. These commands regenerate the corresponding tables.

~~~powershell
uv run --frozen python scripts/optical_lower.py
uv run --frozen python scripts/optical_separation.py
uv run --frozen python scripts/optical_lower_eval.py
uv run --frozen python scripts/optical_lower_corruption.py
uv run --frozen python scripts/optical_lower_high.py
uv run --frozen python scripts/optical_frame.py
uv run --frozen python scripts/optical_frame_audit.py
~~~

The [witness check](optical_lower_witness.json) covered 1,352 constructions with maximum absolute error below 1.8e-15. The separation grid covered 112 cases, including quantization. An initial numerical check exposed sensitivity near unit correlation. The implementation relaxes the normalized ratios slightly to avoid overconfident exclusions from roundoff. These checks do not establish a general floating-point error bound.

### Controlled scenes

Each row pools four widths and 16,000 forced white writes in [simulated scenes](optical_lower_sim.csv). Scenes recur across noise settings. No optical control was rejected.

| Noise bound | Upper only | Trust all lower sites | Allow one wrong lower site |
|---|---:|---:|---:|
| 0 | 10,268 | 10,739 | 10,408 |
| 0.001 | 10,144 | 10,507 | 10,239 |
| 0.015 | 9,024 | 9,171 | 9,055 |

In the [neighbor corruption test](optical_lower_corruption.json), writing white changed 12,532 of 24,000 trials. Trusting every lower limit gave 7,740 contradictory neighborhoods and six false center exclusions. Allowing one lower deletion gave zero of each. The deletion acts on all constraints from that site together. It assumes valid upper limits and protects against one erroneous lower site. Exhaustive omission was checked on 200 patches.

### Camera evidence

- In [captured high-contrast neighborhoods](optical_lower_high.csv) with artificial white writes, the robust test detected 44,593 of 44,903 versus 44,585 using upper limits alone. The gain was 0.018 percentage points. Trusting all lower sites gave 6,278 contradictory contexts among 44,939 neighborhoods before restricting to unsaturated centers.
- At [mapped camera defects](optical_lower_camera.csv), the robust test added zero detections on both cameras. The reference masks are incomplete. Repeated observations of a detector site are dependent.
- The [full-frame comparison](optical_frame_metrics.csv) evaluates upper-only rules and simple rankings. At 1,000 inspections per frame the full upper-only score recovered 1,988 Andor and 5,994 M45 reference hits. The axial mean ratio recovered 1,991 and 5,998. These are reference hits under equal budgets, with no independent ground truth for every remaining pixel.
- At fixed thresholds the full upper-only rule gave 8,028 reference hits in 11,254 Andor alerts and 7,390 in 7,795 M45 alerts. The [nine extra Andor hits](optical_frame_nine.csv) compare full upper bounds with two-point supports. Only three survive an extra code of allowance. The [82 additional off-mask readings](optical_frame_margins.csv) all had both dark medians above 120 ADU, so their status is uncertain.

## What would change the decision?

Use an independent field with close stellar pairs, unsaturated short exposures to locate optical peaks, dithered long exposures to separate detector-fixed events and separate dark frames. Estimate the minimum width and uncertainty allowances on calibration frames only. Freeze them before scoring. Compare the robust bound, full upper-only bound, two-point supports and axial mean ratio. Report paired differences by independent field, verified optical rejections, abstentions and confirmed extra detections at equal inspection budgets. If the effect disappears under plausible calibration changes or simple ratios tie it, restrict the paper to the mathematical limit.
