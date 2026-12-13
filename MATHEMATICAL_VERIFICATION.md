# Mathematical verification of censoring-aware SWaD-PnP

This report covers the fixed-parameter data update for the censored replacement model. The frozen Kodak benchmark remains reproducible with its original source hashes. The stable endpoint implementation is available for prospective experiments in [censored_numerics.py](src/swad_pnp/censored_numerics.py).

## Measurement law and quantization

Let \(m_i=(Ax)_i\) and let \(U_i\) have Gaussian variance \(s_i^2>0\). The inlier stream observes \(Y_i=\min(1,\max(0,U_i))\). Relative to Lebesgue measure on \((0,1)\) plus mass-one atoms at zero and one, the inlier density is

\[
g(y;m,s)=
\begin{cases}
\Phi(-m/s),&y=0,\\
\phi((y-m)/s)/s,&0<y<1,\\
\Phi((m-1)/s),&y=1.
\end{cases}
\]

The interval integral is \(\Phi((1-m)/s)-\Phi(-m/s)\). Adding the two tail masses gives one. Uniform replacements have density one in the interior and zero mass at the endpoints. Salt-and-pepper replacements have mass \(1/2\) at either endpoint and zero density in the interior. A convex combination of these laws integrates to one. The observation mask restricts the likelihood product to observed samples. A missing entry contributes zero precision to the reconstruction system.

In the synthetic simulator, independent Poisson counts divided by their peak and Gaussian read errors give conditional pre-clipping variance \(a m+b\), where \(a=1/\text{peak}\) and \(b=\sigma_{\mathrm{read}}^2\). The reconstruction uses its Gaussian approximation and freezes a pilot-based variance map. Gaussian tails can differ from Poisson–Gaussian tails, especially at low counts. Conditional independence is an assumption of this reconstruction likelihood and follows the synthetic noise streams given the clean image and known blur.

Rounding to \(b\)-bit code values changes the likelihood to probability masses. With step \(\Delta=1/(2^b-1)\), a lower endpoint code represents \(U\le\Delta/2\), the upper endpoint code represents \(U\ge1-\Delta/2\), and an interior code covers the difference of two normal CDF values at its bin edges. Uniform replacements now put mass \(\Delta/2\) at each endpoint and \(\Delta\) at each interior code. Salt-and-pepper probability remains \(1/2\) at either endpoint. Conditional targets are means over the corresponding Gaussian tail or finite interval. A quantized endpoint therefore combines saturated inliers, near-boundary rounded inliers, and possible replacements. The frozen experiment scored continuous floating-point observations before storage as display images.

## Responsibilities and conditional moments

For component \(k\) with likelihood \(g_k\), the posterior probability is \(r_k=\pi_k g_k/\sum_j\pi_jg_j\). The denominator is positive for possible observations. With two nonnegative replacement rates and strictly positive inlier rate, this holds at every endpoint and in the interior. Zero component probabilities remove the corresponding component from the logarithmic sum. Conditioning on a component with posterior zero does not require computing a latent target for it.

For a lower endpoint, write \(a=-m/s\) and \(\ell(a)=\phi(a)/\Phi(a)\). The first two standardized normal moments conditional on \(Z\le a\) are \(-\ell(a)\) and \(1-a\ell(a)\), by integration by parts. Thus the latent inlier mean is \(m-s\ell(a)\) and its variance is \(s^2[1-a\ell(a)-\ell(a)^2]\). For the upper endpoint, apply the lower-tail result to \(-Z\) with \(a=(m-1)/s\). The mean becomes \(m+s\ell(a)\) and the variance formula uses that upper-tail value of \(a\). The continuous interior target is \(y\), with conditional variance zero.

With the pilot and \(s\) fixed, the expected complete-data log likelihood for the mixture proportions is \(\sum_k N_k\log\pi_k\), where \(N_k=\sum_{i\in\Omega}r_{ik}\). The code adds \(1/2\) to each component count. This maximizes the EM auxiliary objective with a symmetric Dirichlet prior of parameter \(3/2\), yielding \((N_k+1/2)/(|\Omega|+3/2)\). It is an update for the penalized likelihood. Empty observed support leaves the symmetric prior mode.

## Majorization and the linear solve

Take conditional expectation under the reference posterior for the component and, for inliers, the latent Gaussian sample. Jensen's inequality bounds the change in negative observed log likelihood above by the expected change in negative complete-data log likelihood. Only the inlier quadratic depends on \(x\). Conditional Gaussian variance is constant with respect to the trial \(x\), so it cancels in the difference. The remaining difference is

\[
F(x)-F(z)\le Q_z(x)-Q_z(z),\qquad
Q_z(x)=\tfrac12\sum_{i\in\Omega}r_{ig}\,((Ax)_i-t_i)^2/s_i^2.
\]

The bound is exact at \(x=z\). The two differentiable objectives have the same gradient there because their shifted difference is nonnegative and has a minimum at \(z\). This argument fixes the component rates and variances and uses the same linear \(A\) in both objectives. It pertains to the data term and its surrogate.

Adding a positive proximal penalty \(\rho\|x-z\|^2/2\) makes the Hessian \(A^\top W A+\rho I\) positive definite, even with all weights zero. For \(A=I\) the solution is \((w_i t_i+\rho z_i)/(w_i+\rho)\). For blur, the circular preconditioner with mean nonnegative weight has strictly positive eigenvalues. In exact arithmetic, PCG started at \(z\) minimizes the augmented quadratic over nested affine Krylov spaces. Consequently, even a truncated solve reduces or preserves the augmented surrogate relative to \(z\), which also bounds the data term after the unmodified \(x\)-step. In finite precision, that statement can be checked by objective evaluation. Clipping the data iterate, applying DRUNet, and changing the continuation level each fall outside the argument.

## Stable endpoint correction

For positive standardized distance \(t\) into the display range, the excess mean beyond a clipping boundary is \(s[\phi(t)/\Phi(-t)-t]\). The frozen code subtracts two large log values to obtain the Mills ratio and then subtracts quantities of order \(t\). Both operations lose relative accuracy when the desired excess is of order \(1/t\). The stable implementation uses the scaled complementary error function for moderate \(t\). At \(t\ge5\) it evaluates the excess directly as the continued fraction \(1/(t+2/(t+3/(t+\cdots)))\), truncated at order 20. It returns the signed excess as a separate tensor because \(1+\epsilon\) can round to one. A log likelihood whose magnitude exceeds the floating-point range still underflows to negative infinity. The verification covers finite ratios up to \(10^6\), including \(t=231\) near the frozen variance floor at the largest in-range intensity distance.

The executable check compares the excess independently with adaptive quadrature of the scaled density proportional to \(\exp(-t u-u^2/2)\) on \(u\ge0\). It also integrates the complete likelihood, exercises the quantized likelihood, checks tangency against finite differences and tests a censored weighted system against its dense solution.

The continued fraction follows from the complementary-error-function fraction after setting its argument to \(t/\sqrt{2}\), inverting the Mills ratio, and removing the leading \(t\). [NIST DLMF, §7.9](https://dlmf.nist.gov/7.9)

## Measured checks

Run on CPU and CUDA using PyTorch 2.14.1+cu130. [Numerical results](phase2_evidence/censored_math_verification.json)

| Check | Measured outcome |
|---|---:|
| Largest normalization error in twelve Gaussian-mixture integral checks | \(1.18\times10^{-13}\) |
| Largest finite-difference versus surrogate gradient error | \(1.81\times10^{-8}\) |
| Penalized log likelihood over eight EM updates | \(-8.40566\) to \(-4.81275\), monotone |
| Identity solution relative residual | \(1.31\times10^{-18}\) |
| Three-step blur surrogate, initial to final | 11.22725 to 1.38446 |
| Exact blur surrogate and three-step relative residual | 0.80223 and 0.03382 |
| Stable float32 maximum relative excess error across both devices | \(3.20\times10^{-6}\) |
| Stable float64 maximum relative excess error across both devices | \(8.12\times10^{-14}\) |

At standardized distance 231, the frozen float32 lower-tail target had the wrong sign on CPU and CUDA, with relative excess error 54.94. At such distances, a nonzero endpoint replacement probability drives the inlier responsibility to effectively zero. An inlier-only update can still use the erroneous target. The test did not measure the effect of this rounding error on full-image reconstructions.

In the specified scalar quantization example, \(m=0.03\), \(s=0.02\), and mixture rates of 0.11 and 0.07, 8-bit rounding changes the probability of the lower endpoint from 0.08978 to 0.10120. This example concerns the observation law and has no benchmark PSNR implication.

Reproduce the checks from the project root. Choose a fresh output path.

```powershell
$env:PYTHONPATH=(Resolve-Path src).Path
.\.venv\Scripts\python.exe tests/verify_censored_math.py phase2_evidence/censored_math_replay.json
```
