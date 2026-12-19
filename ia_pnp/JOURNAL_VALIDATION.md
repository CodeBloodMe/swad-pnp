# Additional validation for SWaD-PnP

## Expanded calibration transfer

The expanded acquisition study used 30 images, with 12 from Kodak and 18 from CBSD68 outside the frozen conference image selection. The primary sensitivity excludes the six images used in the earlier pilot. Each of the 24 remaining images contributes the same two sensor states. Bootstrap intervals resample photos, keeping both sensor states within a photo. The shot/read case uses the same denoiser and measurements across allocation arms subject to the stated mask budget.

At exact modeled reference yield, allocating two sites per 64 to the reference increased shot/read MSE from 12,546 to 13,729 electrons squared on the 24 additional photos. The paired difference was approximately +1,183 with a descriptive interval of −1,097 to +3,758. Eight and sixteen sites increased MSE to 37,369 and 80,763 respectively. This contradicts generalizing the earlier favorable six-photo result. In mixed replacements, post-restoration gain rescaling outperformed applying the reference calibration inside the data step at each tested allocation on the additional photos. [Expanded results](real_calibration/reference_budget/expanded_without_pilot.json)

## Real captured scenes

The 15 full-resolution LOL evaluation images are paired rendered photographs. Every method used the same input-only exposure adjustment, four denoiser calls and identity forward operator. The mean photo PSNR was 16.303 dB for exposure adjustment alone, 16.718 for HQS, and 16.684 for SWaD-PnP. This checks the denoising method on real low-light scenes after a fixed rendering-domain exposure adjustment. The target differs in illumination as well as noise, so the test is not calibrated RAW radiometry or real non-blind deblurring. [Real paired source](https://arxiv.org/abs/1808.04560) · [Rows](journal_lol_results.json)

## Baselines and adaptive parameters

The motion panel uses 16 CBSD68 photos outside the frozen conference and expanded calibration panels. The acquisition simulation uses a fixed known 13-pixel motion kernel, Poisson and Gaussian noise, both replacement types and missing observations. Frozen SWaD-PnP averaged 23.737 dB versus 22.371 dB for matched HQS. Refreshing both noise variance and mixture rates reached 23.797 dB. Refreshing rates alone gave 23.791 dB and refreshing variance alone gave 23.755 dB. Variance refresh fits the interior posterior-weighted residual variance and damps it against the preceding estimate with fixed floor and ceiling. These small changes support retaining the simpler frozen version as the main method. [Motion results](journal_motion_results.json)

For Shu et al., one comparison isolates the non-saturation mask with the same prior and continuation as SWaD-PnP. A second implements their Eq. (7) Poisson stretching target in an independent ADMM loop and compares against the same loop without stretching. Neither implements their full blend, saturation-awareness mechanism and non-saturated-region optimization. The mask scored 22.157 dB in the motion panel. The Eq. (7) variants coincided at 21.349 dB there because the predictions never activated stretching. In a separate detector-overexposure panel, stretching changed mean PSNR by −0.024 dB against the same Poisson loop. This is a controlled component comparison, with no claim of superiority against the full published method. [Original paper](https://openaccess.thecvf.com/content/WACV2024/papers/Shu_Deep_Plug-and-Play_Nighttime_Non-Blind_Deblurring_With_Saturated_Pixel_Handling_Schemes_WACV_2024_paper.pdf) · [Component results](journal_shu_component_results.json)

## Scope of convergence

For a fixed quadratic data surrogate with positive semidefinite Hessian H, its proximal map with penalty \(\rho>0\) has Lipschitz constant at most \(\rho/(\rho+\lambda_{\min}(H))\). This follows by subtracting the normal equations and diagonalizing H, or by strong monotonicity for a convex constrained proximal step. Composition with a denoiser of Lipschitz constant L is contractive if \(L\rho/(\rho+\lambda_{\min}(H))<1\). Then the fixed-map iteration converges to its unique fixed point. Rank deficiency gives \(\lambda_{\min}(H)=0\). Neither global Lipschitz control for the frozen DRUNet nor a fixed quadratic when responsibilities move has been demonstrated. This conditional fixed-map result therefore does not establish convergence of the deployed continuation or of adaptive nuisance updates.

## Independent calibration

The published radiometric study has two physical LOROS camera units from one lab. The match-band repeat on the second unit was inconclusive. The external image benchmarks below do not supply traceable absolute electron yields and cannot validate the finite-sample acquisition bound. A replicated physical allocation study still needs such a reference and independent calibration sessions. Keep the LOROS result conditional. [Calibration transfer report](real_calibration/reference_budget/README.md)
