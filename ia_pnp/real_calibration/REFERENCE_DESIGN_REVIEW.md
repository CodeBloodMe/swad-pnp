# Reference Budget Design Review (`ia_pnp/real_calibration`)

Read-only review of `RESEARCH_PROGRESS.md` (14 Dec 2026 entry and journal roadmap), `ia_pnp/real_calibration/README.md`, `white_reference.py`, `bounds.py`, `SWAD_PNP_JOURNAL_PLAN.md`, and `SWAD_PNP_PROOF_AND_VALIDATION_PLAN.md` for the planned 64-pixel comparison (`64/0`, `56/8`, `48/16`).

---

## 1. Fairness & Oracle Audit of `64/0` vs. `56/8` vs. `48/16`

### A. Potential Oracle Information in Reference Arms
- **Multi-frame PTC slope leakage (`white_reference.py`):** In `white_reference.py`, `slopes` (`reported = 78481.45` DN/s and `even/odd` refits `[78180.15, 78209.84]`) are estimated from **36–73 multi-exposure full-frame averages** in `FGS99L10_3_550_ptc.csv`, while `radii(model, x, 12, 64, ...)` scores all 64 pixels on the scene with **no finite `r`-pixel reference likelihood**. If the `56/8` or `48/16` arms use pre-fit `b` or `gain` bounds without forcing inference through **only `r ∈ {8, 16}` noisy `10 ms` reference codes**, the reference receives oracle calibration unavailable in a single-shot 64-pixel acquisition.
- **Discrete 4-state identification shortcut:** The four measured LOROS runs (`FGS99L10`, `FGS99L2`, `FstarS5L10`, `FstarS99L10`) actually had different lamp/slit fluxes (`response` spanning `1,732` to `1,279,340` DN/s in their `derived_properties` CSVs), and `bias_dn` / `dark_rate` only take four discrete point combinations. Restricting states to just 4 discrete points lets estimators eliminate states via tiny nuisance signatures instead of bounding continuous gain/bias uncertainty.
- **Scale & variance bottleneck at `r ∈ {8, 16}`:** With `r = 8` pixels, variance estimation from noisy reference samples has ~53% relative SE ($\sqrt{2/(r-1)}$), far wider than LOROS's 1.9% gain spread (`4.706–4.797 e-/DN`), whereas mean DN at a single bright white level constrains `gain * white_flux` jointly unless the true white flux is already known.

### B. Shared Response Uncertainty Representation
- **Fixed `b` forces artificial gain cancellation (`white_reference.py`):** Fixing `white_flux_dn_s = b` across all four runs gives `signal_scale = gain * b * EXPOSURE / nominal`, causing conversion `gain` to cancel almost completely from scene mean DN (`0.000060%` ambiguity at `8,192 e-`), whereas real `split_fit_sensitivity` only adds `~0.386%` because `even/odd` PTC slopes vary slightly on one curve.
- **Missing joint `(64 - r, r)` state coupling:** Currently `white_reference.py` crosses `4 states × 3 slopes` independently on `64` pixels without multiplying an explicit `r`-pixel reference affinity $A_{\text{ref}}(\theta, s)^r$ using the **same latent sensor state and white flux** inside each admissible world. Moreover, **true white-standard flux uncertainty** ($b$, which scales both scene illumination if shared vs. reference-only illumination if independent) is not yet separated cleanly from **sensor gain** ($k_{\text{adc}}$, which enters variance-to-mean and dark/read DN scaling).

### C. Known-Sensor Baseline Isolation
- Comparing unknown-sensor `(64 - r, r)` solely against a **full-budget `N = 64` known-sensor baseline** (`bounds.py`) **confounds two opposing terms**: (1) the reduction in calibration ambiguity from the `r` reference pixels, and (2) the finite-sample variance increase from shrinking the scene sample from `64` down to `64 - r` (losing `12.5%` and `25%` of scene pixels, raising shot/read std by `~6.9%` and `~15.5%`). Without same-allocation known-sensor controls (`56` and `48` scene pixels), pure calibration-uncertainty cost cannot be separated from pixel-budget opportunity cost.

---

## 2. Up to Three Concrete Changes

1. **Enforce an explicit `(64 - r, r)` joint likelihood and restrict reference inputs to `r` simulated `10 ms` codes:** Evaluate joint Hellinger affinity $A_{\text{scene}}(x; s, \theta)^{64-r} A_{\text{ref}}(s, \theta)^r$ under a common sensor state $(s, \theta)$, and feed achievable estimators *only* the `(64 - r)` scene codes and `r` single-exposure reference codes—never `FGS99L10_3_550_ptc.csv` slopes—paired with a continuous envelope check (`box_bounds.py` ranges) alongside the 4 discrete states.
2. **Factor conversion gain ($k_{\text{adc}}$) from shared white-reference flux/QE ($b_{\text{ref}}$):** Explicitly parameterize `signal_scale` so world pairs can vary **both** $k_{\text{adc}}$ (affecting DN shot-noise variance-to-mean and dark/read scale) and $b_{\text{ref}}$ (evaluating both a known physical white standard and bounded shared reference-flux drift in a single world).
3. **Add matched-scene-count known-sensor controls (`N - r` scene pixels, known $\theta$):** Report `(64, known)`, `(56, known)`, and `(48, known)` alongside the `(64/0, 56/8, 48/16)` unknown-sensor runs so `(unknown - known)` at matched `64 - r` isolates calibration uncertainty cleanly from `(known(64 - r) - known(64))` pixel-budget loss.

---

## 3. Independent Public Camera Calibration Dataset for Replication

- **Dataset:** **ELD (Extreme Low-light Denoising)** camera calibration parameters and multi-camera RAW evaluation dataset (Wei et al., CVPR 2020 / IEEE TPAMI 2021).
- **Source links:**
  - Repository & parameter release: https://github.com/Vandermode/ELD (`camera_params/release/*_params.npy`)
  - Paper: https://arxiv.org/abs/2003.12751 (TPAMI extension: https://arxiv.org/abs/2108.02158)
- **Native bit depth:** **14-bit** for the released Bayer RAW calibration profile and normalization (`white_point = 16383` in `dataset/sid_dataset.py` and `saturation_level = 16383 - 800` in `noise.py` across `SonyA7S2`, `NikonD850`, `CanonEOS5D4`, `CanonEOS70D`, and `CanonEOS700D`; individual per-file EXIF white-level tags in un-downloaded raw captures were not inspected locally).
- **Verified measured / released quantities:**
  - Shot-noise system gain range (`Kmin`, `Kmax`, e.g., `0.0939`–`6.0106` in `SonyA7S2_params.npy` via `camera_params/release/`).
  - Gain-conditioned regression parameters (`Profile-1`) for Tukey-lambda read noise (`G_scale` bias/slope/$\sigma$, shape array `G_shape`), row banding noise (`R_scale`), and channel-wise `color_bias`.
  - Per-channel EXIF black levels (`raw.black_level_per_channel` in `dataset/sid_dataset.py`), an `EMoR` empirical Camera Response Function for `SonyA7S2`, and real paired multi-ISO / multi-exposure RAW scene captures (`ELDEvalDataset`, ISO `800–3200`).
- **Unverified / missing quantities (marked unknown):**
  - Explicit dark-current rate (`dark_current_e` in $e^-/\text{s}$), multi-run raw flat-field PTC / dark-transfer curves (raw bias/flat calibration frames are not included in the GitHub release), and radiometric white-standard flux slope ($b$ in DN/s): **unknown / unreleased** (`Vandermode/ELD/README.md` notes the full calibration scripts and raw calibration frames are withheld due to a business license).
- **One likely limitation:** Because `Vandermode/ELD` publicly releases post-fit `log K` regressions rather than raw multi-exposure PTC/DTC tables or a radiometric white reference, it cannot directly supply empirical multi-run parameter spread (`bias`, `dark_current_e`, `b`) without estimating nuisance ranges indirectly or pairing it with raw bias/dark frames from another laboratory dataset.
