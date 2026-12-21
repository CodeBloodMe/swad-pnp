# Formal verification of the paired optical bound

Run from the repository root with Lean 4.19.0 on PATH, or enter formal with the pinned toolchain active. Only Lean's built-in Init modules are required. No downloaded theorem cache or external math library is used.

~~~sh
python formal/check.py
python scripts/optical_bridge.py
~~~

The first command recompiles [Optical.lean](Optical.lean), checks the printed dependencies of six theorems and records the normalized source SHA-256 in [checked.json](checked.json). The second uses the project's locked Python dependencies. It checks the optical specialization numerically. No numerical result is a proof premise.

## What the kernel checks

| Theorem | Content |
|---|---|
| seven | Each of two seven-element lists passes the window, independence, midpoint, disjointness and boundary-ray sign checks by kernel reduction. |
| capacity | With independent integer offsets in the square and positive projection on (1,3), the midpoint is confined to seven possible locations. |
| survive | At most three unreliable lower sites and three arbitrarily deleted pair keys leave at least one intact member. The lists may overlap or contain duplicates. |
| four | Four faulty sites and four deleted pairs still leave a surviving member with at least one reliable side. |
| protection | If the true signal satisfies the exact normalized square inequalities, retaining outward caps and deleting pairs touched by faulty lower limits preserves acceptance at the true center. |
| linear | In the explicit scalar and square model, every accepted center is bounded by the reference center plus twelve copies of W times the endpoint error for budgets through three. |

The printed dependencies are standard Lean foundations. Absence of additional axioms says nothing about whether a hypothesis describes a physical sensor. All hypotheses appear as arguments or fields of the model.

## Interface to Section VI

**Geometry.** After a signed permutation let the slope difference be (a,b) with 0 ≤ a ≤ b. For twice a at most b the direction is a times (1,2) plus (b−2a) times (0,1). In the other sector it is (b−a) times (1,2) plus (2a−b) times (1,1). The code verifies both rays in each sector exactly. Real cone interpolation, orientation and monotonicity of sinh give Model.sign in the written proof. The finite test index in Lean may contain every ordered orientation. The numerical code identifies equivalent tests by swapping the offsets or negating both. These operations permute the square's coefficients. The key in Lean is the upper half-plane representative, while the implementation uses the smaller array index.

**Scalar laws.** Laws records the order, monotonicity, distributivity, additive identities and fraction property needed in the proof. Ordinary real arithmetic satisfies them. For 0 ≤ x ≤ y take u=x/y when y>0, otherwise u=0. No division by a zero projection occurs. The formal proof is generic over these laws. There is no imported real-number construction.

**Optical input.** For the two-atom reference with mean slope m set X and Y to the hyperbolic sines of the two projected slope differences divided by four inside the function. The centered square uses coefficients of magnitudes

~~~text
a exp(−p·m/2), a exp(p·m/2), b exp(−r·m/2), b exp(r·m/2)
~~~

with signs +, −, −, + and max(a,b)=1. Write N=2(a²+b²). The normalized endpoint functional includes four diagonal terms and eight off-diagonal terms. It uses cap values at p, −p, r, −r, then two copies each at e, −e, then two copies of each negated lower value at d, −d. Each weight is a product of two coefficient magnitudes divided by N. Each magnitude is at most exp(2K) and N≥2. Consequently W=exp(4K)/2 suffices.

The square evaluated on either reference atom is 4(aX−bY)² before division by N. Thus the signed endpoint functional on the reference equals 1 + (4/N)(aX−bY)². This is the input Model.square for every coefficient choice. Lean then chooses the cancelling coefficients, proves exact contact, and bounds the twelve weighted perturbations. The resulting upper estimate is 1 + 6 exp(4K) δ. This condition requires accurate caps even at unreliable lower sites.

For protection, integrate a nonnegative square and normalize by its positive center coefficient magnitude. Zero center coefficients follow by continuity from strictly positive coefficients in the finite-cap case. The independent upper-only inequality is required at the true center and can only tighten the upper estimate. Every accepted center obeys the tested inequalities, so their uniform upper bound passes to the supremum.

**Verification boundary.** The analytic specialization just described, optical integration, real instantiation, supremum argument, matching lower example, four-fault secant estimate and five-fault strict gap are written proofs. The Lean development checks the finite and conditional stability results. It does not establish a fully mechanized real-analysis theorem, machine arithmetic safety, or bibliographic priority.

## Regression and falsification

The [bridge test](../scripts/optical_bridge.py) checks the actual 26 matrix representatives for coverage and tests the signed endpoint identity over eight signed permutations, both slope sectors, coincident slopes, boundary slopes and nearly tied slopes. The [summary](../phase4_final/optical_bridge.json) reports a maximum absolute residual below 1.56e-15 across 15,008 evaluations with atom slopes bounded by one.

The [sensitivity table](../phase4_final/optical_capacity.csv) holds the same four damaged lower endpoints fixed and varies the rule's budget. With exact remaining endpoints the four-budget excess was below 3e-12 and the five-budget excess was 0.0314131. The former is at numerical tolerance. This construction isolates the cost of allowing an extra deletion. The four-fault exponent is an upper bound only. The result concerns this paired rule, not a fundamental limit for every optical estimator.
