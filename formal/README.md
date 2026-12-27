# Formal checks for the optical bounds

## Two budgets

Run `lean formal/OpticalBudget.lean` with Lean 4.19.0, or use the combined checker below. In Theorem 1, instantiate `Budget.common` with the ordinary order, maximum, and multiplication by the allowance. The two inputs are the scaled profiles, with the exceptional sets fixed. Apply `Budget.cutoff` first to ascending ratios using the threshold r/γ, then to descending ratios using γr and the reverse order. Indices start at zero. An absent entry imposes no constraint. These checks cover the common-cap elimination and counting on an ordered list. Ratio algebra, sorting, attainment, and the minimax argument remain written proofs.

## Individual-site rule

Run `python formal/check_site.py` from the project root with Lean 4.19.0 on PATH. The check compiles [OpticalSite.lean](OpticalSite.lean) in a fresh directory and records the hashes and dependencies of `geometry`, `siteSurvival` and `anySide` in [site_checked.json](site_checked.json). These cover the finite geometry and counting arguments. The copositivity reduction, analytic rates for the site rule and minimax theorems are written proofs. The measured-library optimization has a separate [rational check](../scripts/optical_response_exact.py).

## Earlier paired bound

[Optical.lean](Optical.lean) uses Lean 4.19.0 core. [OpticalReal.lean](OpticalReal.lean) imports it and mathlib 4.19.0 pinned in [lakefile.toml](lakefile.toml). With Lean and Lake installed, run from the project root.

~~~sh
cd formal
lake update
lake exe cache get Mathlib/Analysis/SpecialFunctions/Exp.lean Mathlib/Tactic/Linarith.lean Mathlib/Tactic/Ring.lean Mathlib/Tactic/FieldSimp.lean Mathlib/Tactic/Positivity.lean Mathlib/Tactic/NormNum.lean
lake env python check.py
cd ..
python scripts/optical_bridge.py
python scripts/optical_sharp_four.py
~~~

The verifier compiles the core in a fresh temporary directory, imports it in the real development, scans the printed axioms of eleven results and records source hashes in [checked.json](checked.json). The recorded run used a local mathlib checkout at the pinned revision and the same modules on LEAN_PATH. The numerical scripts use the locked project dependencies. No numerical result is a proof premise.

## What the kernel checks

| Theorem | Content |
|---|---|
| seven | Each of two seven-element lists passes the window, independence, midpoint, disjointness and boundary-ray sign checks by kernel reduction. |
| capacity | With independent integer offsets in the square and positive projection on (1,3), the midpoint is confined to seven possible locations. |
| survivePair | A complete pair survives whenever the combined lengths of the weakened-site and deletion lists are at most six. |
| surviveSide | At least one side survives when the weakened-site count plus twice the deletion count is at most thirteen. These two counting lemmas cover the directional budgets. The directional analytic proof remains on paper. |
| survive | At most three unreliable lower sites and three arbitrarily deleted pair keys leave at least one intact member. The lists may overlap or contain duplicates. |
| four | Four faulty sites and four deleted pairs still leave a surviving member with at least one reliable side. |
| protection | If the true signal satisfies the exact normalized square inequalities, retaining outward caps and deleting pairs touched by faulty lower limits preserves acceptance at the true center. |
| linear | In the explicit scalar and square model, every accepted center is bounded by the reference center plus twelve copies of W times the endpoint error for budgets through three. |
| realStability | Real exponential identity, coefficient and perturbation bounds through three deletions, given a conservative external cap. |
| windowStability | Real bound with an explicit variational upper-only ceiling. Only hypotheses on the punctured 5 by 5 square are required. |
| linearAttained | Constant zero-slope example forces excess at least δ for every budget through three. |

The printed dependencies are standard Lean foundations. Absence of additional axioms says nothing about whether a hypothesis describes a physical sensor. All hypotheses appear as arguments or fields of the model.

## Interface to Section VI

**Geometry.** After a signed permutation let the slope difference be (a,b) with 0 ≤ a ≤ b. For twice a at most b the direction is a times (1,2) plus (b−2a) times (0,1). In the other sector it is (b−a) times (1,2) plus (2a−b) times (1,1). The code verifies both rays in each sector exactly. The real proof derives the signs from the two rays and monotonicity of the real exponential. The coordinates are assumed already oriented. The finite test index in Lean may contain every ordered orientation. The numerical code identifies equivalent tests by swapping the offsets or negating both. These operations permute the square's coefficients. The key in Lean is the upper half-plane representative, while the implementation uses the smaller array index.

**Scalar laws.** Laws records the order, monotonicity, distributivity, additive identities and fraction property needed in the proof. Ordinary real arithmetic satisfies them. For 0 ≤ x ≤ y take u=x/y when y>0, otherwise u=0. No division by a zero projection occurs. The formal proof is generic over these laws. The realLaws theorem constructs this interface over mathlib's real numbers.

**Optical input.** For the two-atom reference with mean slope m set X and Y to the hyperbolic sines of the two projected slope differences divided by four inside the function. The centered square uses coefficients of magnitudes

~~~text
a exp(−p·m/2), a exp(p·m/2), b exp(−r·m/2), b exp(r·m/2)
~~~

with signs +, −, −, + and max(a,b)=1. Write N=2(a²+b²). The normalized endpoint functional includes four diagonal terms and eight off-diagonal terms. It uses cap values at p, −p, r, −r, then two copies each at e, −e, then two copies of each negated lower value at d, −d. Each weight is a product of two coefficient magnitudes divided by N. Each magnitude is at most exp(2K) and N≥2. Consequently W=exp(4K)/2 suffices.

The square evaluated on either reference atom is 4(aX−bY)² before division by N. Thus the signed endpoint functional on the reference equals 1 + (4/N)(aX−bY)². The refSquare theorem now proves this relation for every coefficient choice. The code uses twice the hyperbolic sine for both projections and compensates in the scale factor. Lean then chooses the cancelling coefficients, proves exact contact, and bounds the twelve weighted perturbations. The resulting upper estimate is 1 + 6 exp(4K) δ. This condition requires accurate caps even at unreliable lower sites.

## Verification boundary

The main theorem windowStability takes a normalized optical lift in the pointwise sequential closure of finite convex mixtures of exponential atoms. Lean first proves the square inequality on a single atom, then propagates it to convex mixtures and their pointwise limits. The reference is parameterized by midpoint m and half difference h with nonnegative ordered coordinates for h. The coefficient bound needs only |m_i| ≤ K. The theorem permits any reference weight satisfying the endpoint conditions, hence includes all physical two-atom weights. The upper-only ceiling is the supremum over optically feasible scaled mixtures. A pair of axial neighbors bounds this supremum. No extra center observation or global neighbor condition is assumed.

The paired ceiling takes the minimum of this cap and the supremum over passing centers. The continuous normalized tests use positive center coefficient magnitude. The equivalence to the unnormalized finite-cap test at zero coefficient follows in the paper model by continuity, adding a positive vector and taking its size to zero. Coordinate relabeling, passage from a physical sensor to this mathematical class, equivalence to the optimized numerical implementation, infinite endpoints and floating-point error are outside the formal claim. The four-fault sharp exponent and five-fault obstruction have separate written proofs. The finite four-fault survival lemma and the seven-midpoint restriction are machine checked.

## Regression and falsification

The [bridge test](../scripts/optical_bridge.py) checks the actual 26 matrix representatives for coverage and tests the signed endpoint identity over eight signed permutations, both slope sectors, coincident slopes, boundary slopes and nearly tied slopes. The [summary](../phase4_final/optical_bridge.json) reports a maximum absolute residual below 1.56e-15 across 15,008 evaluations with atom slopes bounded by one.

The [sensitivity table](../phase4_final/optical_capacity.csv) holds the same four damaged lower endpoints fixed and varies the rule's budget. With exact remaining endpoints the four-budget excess was below 3e-12 and the five-budget excess was 0.0314131. The former is at numerical tolerance. This construction isolates the cost of allowing an extra deletion. The [new scaling experiment](../phase4_final/optical_sharp_four.csv) uses a separate near-degenerate two-atom family. Its three- and four-budget slopes are 0.99990 and 0.67000. The result concerns this paired rule, not a fundamental limit for every optical estimator.
