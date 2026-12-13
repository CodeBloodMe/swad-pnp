# Fixed-weight model and implementation corrections

These derivations specify a candidate corrected inner solve. The archived code implements additional clipping.

## Weighted subproblem

Let \(H\) be circular convolution, \(y'\) a fixed target, \(W\) a diagonal nonnegative matrix of fixed precisions, \(z\) the current prior output and \(\rho>0\). If the blur-domain clamp is retained, minimize
\[
 f(s)+g(x)=\tfrac12(s-y')^\top W(s-y')+\iota_{[0,1]^n}(s)+\tfrac{\rho}{2}\|x-z\|_2^2,\qquad Hx-s=0 .
\]
The box is closed and convex. The feasible set contains zero. Eliminating \(s\) gives a proper lower semicontinuous coercive objective on a closed convex set. Its quadratic part is strongly convex in \(x\) because \(H^\top WH+\rho I\succeq\rho I\). A unique minimizer \(x^\star\) exists and determines \(s^\star\), including when every data weight is zero. Uniqueness of a dual multiplier is unnecessary.

For \(\beta>0\) and scaled multiplier \(d=\lambda/\beta\), the scaled augmented Lagrangian is \(f(s)+g(x)+\frac{\beta}{2}\|Hx-s+d\|^2-\frac{\beta}{2}\|d\|^2\). In the implementation's s-first order, differentiation and componentwise projection give
\[
 s^{j+1}=\Pi_{[0,1]}\frac{Wy'+\beta(Hx^j+d^j)}{\operatorname{diag}(W)+\beta},\quad
 x^{j+1}=(\beta H^\top H+\rho I)^{-1}[\beta H^\top(s^{j+1}-d^j)+\rho z],
 \quad d^{j+1}=d^j+Hx^{j+1}-s^{j+1}.
\]
The division is elementwise. The FFT numerator is \(\beta\overline{\hat h}\mathcal F(s-d)+\rho\mathcal F z\); the denominator is \(\beta|\hat h|^2+\rho\). Taking the real inverse transform completes this unconstrained x-update. Clipping x afterward generally violates its normal equations. Imposing an additional box on x requires a proper constrained solve or another split.

For this block order, the primal residual is \(Hx^{j+1}-s^{j+1}\). The standard dual residual in the first block's space is \(-\beta H(x^{j+1}-x^j)\), up to sign. If the order is reversed the usual expression involves \(H^\top(s^{j+1}-s^j)\). Record both norms and scale absolute/relative tolerances with dimension and iterate norms. Initialize \(d=0\) for a fresh subproblem. When warm-starting a scaled dual across a change in \(\beta\), multiply by \(\beta_{\rm old}/\beta_{\rm new}\) to preserve the unscaled multiplier, or explicitly restart it. Historical code rescales the separate outer ADMM dual u but carries the inner d unchanged. Log cap hits and residuals. For an infeasible iterate report split objective and feasibility separately, or evaluate the eliminated constrained objective only on feasible points.

Three truncated iterations give a candidate iterate. For accuracy/runtime comparisons use CG against the unconstrained system with the box disabled in **both** methods, or use a high-accuracy constrained reference on the same box problem. CG followed by clipping generally solves neither constrained problem exactly. Fixed-weight convexity places no convergence guarantee on changing masks, variances, continuation or a pretrained nonlinear denoiser.

## Hard weighting, proxies and conditional equality

For fixed scales \(\sigma_i>0\), write \(u_i=r_i/\sigma_i\). Away from the kink, the slope of \(\frac12\min(u_i^2,c^2)\) divided by \(u_i\) is \(\mathbf1(|u_i|<c)\), with the continuous weight at zero defined as one. Equivalently minimize \(\frac12[m_i u_i^2+(1-m_i)c^2]\) over binary \(m_i\). With frozen inlier scales this yields a weighted least-squares step. The legacy cutoff, mask-normalized and capped precision, changing scales, ROAD rules and prior-based refresh break that single fixed-loss derivation. Describe the implemented procedure as iterative hard residual reweighting. At \(W_{ii}=0\), the fidelity is independent of \(y'_i\), while using a proxy in a later variance fit, a repair or a denoiser can still change the iterate.

Induction proves a conditional identity for unmasked blur if both algorithms begin at identical x,z, use identical reference sigma, schedules, clipping conventions and deterministic denoiser, and execute the same uniform data and scalar-prior updates at every step. The historical preprocessing can violate the reference-sigma premise even with the gate inactive. Record actual parity and false activations independently.

## Interpretation of the observation noise map

Hold W,z fixed and disregard active box constraints and clipping for this local linearization. Set \(B=(H^\top WH+\rho I)^{-1}H^\top W\). For independent observation errors with covariance \(\Sigma_y\), the data-step contribution to image covariance is \(B\Sigma_y B^\top\). Its diagonal usually differs from the observation variance and it has off-diagonal terms. Data-dependent W and z introduce further dependence. A normalized Haar map supplied to the prior is therefore a conditioning feature. Test scalar conditioning, the observation-map heuristic and a propagated-diagonal approximation with equal precision weights before claiming calibration.

For kurtosis use the fourth central empirical moment divided by squared second moment on a specified valid support. Estimate the trigger's operating characteristics on correlated restoration residuals. Degenerate samples carry insufficient information. A finite variance floor alone cannot turn them into evidence of Gaussianity.
