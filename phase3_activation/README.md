# Degradation-aware activation experiment

## Protocol

McMaster contains 18 cropped images from eight source photographs. The source mapping from Figures 4–5 is `1–2 | 3–4 | 5–6 | 7–8 | 9–13 | 14–15 | 16–17 | 18`. Development used crop IDs 1, 2, 4, 5, 7, 8, 10 and 12 from parent photographs 1–5. Validation used crop IDs 14–18 from parents 6–8. Crop 13 belongs to the same photograph as crop 12 and was excluded from validation. The initial run with a provisional crop split was interrupted during development. Its partial output is retained outside the completed run directory and excluded from the analysis. The earlier McMaster weighting screen used development crops only. [Author dataset page and manuscript](https://www4.comp.polyu.edu.hk/~cslzhang/CDM_Dataset.htm).

Each 256×256 center crop used three separately seeded corruption draws. Identity regimes were Gaussian read noise at SD 15 or 25, shot/read noise at peak 30 and read SD 15, and the same shot/read regime with 1% salt-and-pepper, 10% salt-and-pepper, or 10% random replacement impulses. Blur transfer used a fixed curved 19×19 circular motion kernel with Gaussian noise at SD 20, or shot/read noise at peak 40 and read SD 10 with 5% salt-and-pepper. It repeated the latter with 20% missing pixels. All Gaussian SDs here use the 8-bit convention. The observation and validity-mask hash must agree across methods on each draw.

Every restoration branches after a shared HQS pilot. Both denoising branches then make three additional DRUNet calls with the same scalar schedule. The robust branch uses the ROAD-repaired observation. In blur mode both robust solvers use the same fixed ROAD inlier weights and compare three unboxed ADMM or PCG steps per subproblem. Each starts from the previous prior output. ADMM starts its dual at zero and can stop early on residual tolerances. The masked HQS baseline uses PCG with every known observed pixel given unit weight. Policies select from already executed, deterministic branches. The type oracle knows whether impulses were planted. It ignores actual branch quality and the spatial ground-truth support.

The original gate combines the ROAD fraction and Pearson kurtosis of the pilot residual. The candidate switches use the ROAD fraction, kurtosis of the locally standardized residual, or the fraction of standardized residuals beyond four robust standard deviations. The local scale map comes from the valid, ROAD-screened Haar estimate with a floor. Each color channel's standardized residuals are median-centered and scaled against candidate inliers. Candidate thresholds and the 0.10 dB bound on loss from HQS in each development regime without planted impulses are defined in the runner. Selection maximizes mean gain across the three impulse-bearing regimes among candidates satisfying the bound. Configuration and candidate results are written before opening validation crop files. The same gate is then evaluated on inverse problems without retuning.

Means average seeds and crops within each source photograph, then weight the three validation parents equally. Exploratory intervals resample whole parent photographs. Three parent photographs give limited coverage of natural-image texture and too few independent units for strong inference. ROAD confusion counts are pooled by smooth and texture regions using the true pre-noise signal's top gradient quartile to define texture. These counts score the initial pixel-level detector. Image-level gate activations have separate counts. Per-path timing adds synchronized common pilot, selected branch and applicable routing pieces. It includes the full candidate feature computation for the blind and legacy policies and uses a fixed branch order. These are pilot timings on the Quadro T1000, without a dedicated runtime-order experiment.

## Results

Development selected **Pearson kurtosis > 5.0 on locally standardized residuals**. The selected rule met the no-impulse bound in all three development control regimes and had a mean gain of 3.82 dB across the three impulse-bearing development regimes. Selection repeated with each development parent left out returned the same threshold. The frozen rule was applied once to the three reserved parents. [Frozen configuration and all development trials](scene_disjoint/frozen_rule.json).

| Reserved regime | HQS (dB) | Always repair (dB) | Frozen gate (dB) | Gate activations |
|---|---:|---:|---:|---:|
| Gaussian 15 | 34.33 | 33.36 | 34.33 | 0 / 15 |
| Gaussian 25 | 31.04 | 30.94 | 31.04 | 0 / 15 |
| Shot/read | 27.76 | 28.48 | 27.76 | 0 / 15 |
| Shot/read + SP 1% | 25.10 | 28.65 | 28.65 | 15 / 15 |
| Shot/read + SP 10% | 17.50 | 28.41 | 28.41 | 15 / 15 |
| Shot/read + random impulses 10% | 21.99 | 28.93 | 28.93 | 15 / 15 |
| Motion + Gaussian | 26.31 | 26.29 | 26.31 | 0 / 15 |
| Motion + shot/read + SP 5% | 20.99 | 24.01 | 24.01 | 15 / 15 |
| Masked motion + shot/read + SP 5% | 17.27 | 19.63 | 19.63 | 15 / 15 |

The switch agreed with the corruption-type oracle on all 135 reserved draws (75 impulse-bearing and 60 without planted impulses). The legacy ROAD/raw-kurtosis switch activated on 26 of the 30 Gaussian-only denoising draws and all 15 Gaussian motion-blur draws. The new policy exactly reused HQS in Gaussian cases, giving up the 0.71 dB improvement that always repairing produced on the shot/read-only condition. An oracle that chose the better restoration per draw would answer a different question. [Policy summaries and paired intervals](scene_disjoint/policy_summary.csv) · [Denoising rows](scene_disjoint/validation_policies.csv) · [Blur and masking rows](scene_disjoint/transfer_policies.csv) · [Result figure](activation_results.pdf).

Pixel-level detection is less complete than image-level routing. Under Gaussian 15, the ROAD false-positive rate was 0.32% in smooth regions and 2.30% in textured regions. Under random replacement at 10%, ROAD recall was 50.17% in smooth regions and 42.91% in textured regions. Exact image-level routing in this pilot therefore does not substantiate the manuscript's original impulse-rejection claim. [Pixel-level detection summary](scene_disjoint/road_detection_summary.csv).

With matched ROAD weights in blur, ADMM's PSNR difference versus PCG was +0.040 dB for mixed motion and −0.043 dB for masked mixed motion. ADMM averaged 1.7 and 10.2 ms less per robust branch respectively. All 135 ADMM subproblems reached the three-step cap. The differences do not establish a reproducible speed advantage or justify selecting an inner cap for publication. Keep PCG as the reference for these gate results and use a wider solver budget sweep for the final choice. [Solver comparison](scene_disjoint/solver_summary.csv).

The activation experiment supports a narrower contribution than a jointly optimized robust solver. It demonstrates a gate for a specific fixed repair branch under simulated impulse corruptions. The experiments used a single prior, two impulse distributions, one motion kernel and three held-out source photographs from the development dataset family. Further validation must use new source scenes, broader severity and kernel sweeps, and stronger eligible comparators.

## Reproduction

Use the cached DRUNet checkpoint from the Phase 1 manifest. From the project root, run the following in PowerShell. The output directory must be new.

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
$env:HF_HUB_OFFLINE='1'
.\.venv\Scripts\python.exe scripts/run_activation_benchmark.py --archive data/McMaster_official.zip --out phase3_activation/reproduction
.\.venv\Scripts\python.exe scripts/summarize_activation_benchmark.py phase3_activation/reproduction
.\.venv\Scripts\python.exe scripts/plot_activation_benchmark.py phase3_activation/reproduction/policy_summary.csv phase3_activation/reproduction/activation_results.pdf
```

[Pinned checkpoint and source hashes](provenance.json).
