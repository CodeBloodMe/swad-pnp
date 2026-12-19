# Optical consistency evidence and novelty assessment

**REVISE.** The strongest candidate is an explicit finite-width error bound for a patch with one ambiguous white site and a numerical study of how much detectable support survives uncertainty. A broad new detector claim is weak. The largest outstanding question is whether independently measured optical constraints are tight enough for that bound to matter.

## Prior-art boundary

The targeted search covered optical PSF filters, CCD impulse detection, saturation and outlier deconvolution, uncertain forward operators, set-membership fault detection and Gaussian scale space. The following primary works constrain the claim.

* Rhoads already treats optical spread as a way to distinguish a point source from an impulsive artifact and derives false-alarm control. Van Dokkum already handles undersampled sources by local structure. Zhang and Bloom already combine learned detection and repair. A simple Laplacian or a PSF score in the pilot is only a component comparison. [Rhoads](https://arxiv.org/pdf/astro-ph/0002041) · [van Dokkum](https://arxiv.org/abs/astro-ph/0108003) · [deepCR](https://arxiv.org/abs/1907.09500)
* Cho et al. already address saturation and outlier removal in deconvolution. The current experiment isolates a single sensor site before any deblurring. [Cho et al.](https://cg.postech.ac.kr/papers/deconv_outliers.pdf)
* Korolev and Lellmann already derive one-sided feasible inequalities for imperfect image operators. Bungert et al. develop the general regularization theory. The two operator envelopes and LP duality are adaptations. [Korolev and Lellmann](https://arxiv.org/abs/1708.01244) · [Bungert et al.](https://arxiv.org/abs/2005.14131)
* Harirchi et al. already use model invalidation for guaranteed fault detection. Separating two feasible sets is established reasoning. The narrowest-width reduction follows from the positive convolution semigroup when available. [Harirchi et al.](https://arxiv.org/abs/1704.05947) · [Lindeberg](https://www.csc.kth.se/~tony/book-ch4.html)

The explicit tap-radius slack enclosure in Proposition 2 specializes these ideas to a shared truncated Gaussian width. Its proof is short and follows from a coefficient ratio. The search did not establish priority or a broad theoretical advance. A decisive comparison would require the same measured camera model and damage budget for a practical detector and the feasibility rule. The directional retrospective threshold already catches 65 injected sites at zero observed native flags, versus 59 for the interval method. Test-label access makes that threshold optimistic.

## Data and replay

Use the original SIDD-CC RAW test matrices under data/SIDD-CC and the hashes in [the RAW summary](../ia_pnp/real_raw_summary.json). The loader accepts the complete local .mat.resume files or the original .mat names. Download the [capture index](https://huggingface.co/datasets/MhdMohammadi/SIDD-CC/resolve/main/Raw/test/test_scenes_info.txt) into that folder. Index entries 0, 4, 10, 11, 12 and 17 correspond to instances 0020, 0036, 0074, 0079, 0085 and 0123. These are capture instances, with no independent camera count assumed. [SIDD-CC](https://huggingface.co/datasets/MhdMohammadi/SIDD-CC) · [Original SIDD](https://abdokamel.github.io/sidd/)

Run from the root with the project environment.

    python scripts/optical_camera.py
    python scripts/optical_camera_audit.py
    python scripts/check_optical_bound.py
    cd submission/final
    tectonic --keep-logs optical_limits.tex

The [site scores](optical_camera.csv), [per-site decisions](optical_camera_decisions.csv), [paired correction summary](optical_camera_audit.json) and [96 numerical checks](optical_bound_checks.json) are derived data. All candidate windows use original same-phase measurements, preserving negative black-subtracted values. Each injection affects only its own center. Up to five pairs per block were sampled. Reference-based selection and possible overlap limit external interpretation. The 96 checks use the first native and injected site per capture instance, two row sets and four nested intervals. They verify the lower relaxation, monotonicity under interval refinement and the analytic upper bound against the fixed left endpoint. They are floating-point implementation checks.
