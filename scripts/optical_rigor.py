"""Apply current proof clarifications without modifying the archived input editions."""

def revise(s):
    def change(old,new):
        nonlocal s
        if s.count(old)!=1:
            raise ValueError('Expected one occurrence: '+old)
        s=s.replace(old,new)

    change('of an existing filter bank that preserves its decisions under',
           'of a filter bank that retains prior acceptances under')
    change('On 288,990 withheld Hubble ACS response','On 288,990 Hubble ACS development')
    change('On six previously unused\nWFC3 calibration bands','On six planned WFC3 bands, evaluated\nretrospectively for the extension,')
    change('Which previous decisions can we preserve','How can we retain prior acceptances')
    change('from zero.\n\nDivide both explanations',r"""from zero. Set the answer to zero off the feasible domain.
Since $k\le\ell$, on every evaluation input the maximizing
explanation supplies a competitor. Conversely every common
input forces any protective rule to return at least the
competitor's center. Thus $D_{k,\ell}$ is precisely the
supremum of competitor-to-true ratios on common inputs.

Divide both explanations""")
    change(r"""Equality at a threshold consumes no budget. The largest upper endpoint""",r"""Indeed at most $k$ ratios are strictly below $r/\gamma$
and at most $\ell$ strictly above $\gamma r$. Sorting in
opposite orders gives the two cutoffs, with ties free and
no lower test for $\ell=d$. The largest upper endpoint""")
    change(r"""The second equality follows by discarding the $k$ smallest ratios.""",r"""For fixed $x,y$ the best $G$ discards the $k$ smallest ratios.
The finite maximum over $G$ commutes with that over profiles.""")
    change('requirement. Thus $r$ limits','requirement, with $U$ measurable. Thus $r$ limits')
    change(r"""set. This gives coverage. The intervals on means reduce to
\eqref{eq:point} with their upper endpoints in the upper constraints
and their lower endpoints divided by $\gamma$ in the lower ones.""",r"""set. Intersect each mean interval with $[0,\infty)$ first.
For nonempty intervals $[l_i,u_i]$, elimination of $h'_i$
requires exactly $(V\lambda)_i\le u_i$ everywhere and
$(V\lambda)_i\ge l_i/\gamma$ off $F$: take
$h'_i=\max\{l_i,(V\lambda)_i\}$. A zero optimum contributes
zero. Each feasible polytope is bounded by positivity of $V$.
Its value is Borel by enumerating finitely many vertex bases
with fixed matrices and measurable right sides. Maximizing over
$F$ preserves measurability and gives coverage.""")
    change(r"""On the same event, true and candidate square roots are within $2A$.
Since $\min_i h_i\ge c\min_{ij} V_{ij}$, squaring yields""",r"""On the same event, the two square roots differ by at most $2A$,
so $|h'_i-h_i|\le4A\sqrt{h_i+\sigma_i^2}+4A^2$.
Since $\min_i h_i\ge c\min_{ij} V_{ij}$, division gives""")
    change(r"""There are only
finitely many support pairs, each with finite optimal multipliers.
Taking their maximum proves the upper bound.""",r"""Each support pair admits $p=q$ and has bounded objective
since $k<d$. Choose one finite dual optimum per pair.
Taking the largest constant over this finite list bounds every
candidate on the event, whose complement has probability
at most $\beta$.""")
    change(r"""after selecting bright targets.""",r"""after selecting bright targets. The error level is per patch
and does not account for learning filters from that patch.""")
    change(r"""Hence Proposition~\ref{prop:rate} applies with""",r"""For $\|v_j\|_\infty\le K$ and valid finite endpoints
normalized by the same center, Proposition~\ref{prop:rate}
applies with""")
    change(r"""bounds and use $M-P\le(1-e^{-\kappa\|u\|^2})H$.""",r"""bounds. Since $L\le M\le H$ and
$0\le M-P\le(1-e^{-\kappa\|u\|^2})H$, the stated error
bounds both endpoint discrepancies.""")
    change(r"""Lean~4 checks the finite geometry and the two counting steps
for individual deletion.""",r"""Lean~4 checks common-cap elimination and the sorted cutoff
in Theorem~\ref{thm:two}, plus the finite geometry and counting
steps for individual deletion.""")
    change(r"""minimum on the nonnegative unit sphere has a positive
eigenvector on its support. In a repeated eigenspace one
can move to a smaller face without changing the minimum.""",r"""minimum on the nonnegative unit sphere is interior on its
support. There it must be a lowest eigenvalue, since a lower
eigendirection would decrease the form by a small rotation.
In a repeated eigenspace rotate to the first zero coordinate
and check the smaller face.""")
    change(r"""the fixed bank passed. The intermediate extension preserved the old
ceiling and missed just one of these profiles. Restriction can help transfer
at a measurable cost. The split was used during method development,
and the F814W failure shows why a new band needs its own audit.""",r"""the restricted bank passed. The extension missed one of
these profiles. The split informed method development.
The ACS F814W transfer failure and the WFC3 F555W miss
each caution against extrapolating to another band.""")
    change("""Simply replacing the original profiles by their spatial lower
envelopes and reoptimizing over unrestricted directions still missed
106 of the original 200.""",r"""Without rotations or reflections, unrestricted optimization
over the 6,422 spatial minima still missed 106 of the original
200. Below we use all 51,376 transformed profiles for the
matched comparison.""")
    change(r"""Equal weights yield zero while every opposite
pair gives at least one.""",r"""Equal weights yield zero. Symmetric pairs cost at least
one. An inner point of cost zero paired with its opposite
at twice the radius costs $2/3$, still strictly positive.""")
    change(r"""We therefore made two
retrospective comparisons. In each one the competitors must
protect the same set $S$ of rotated and reflected spatial
minima.""",r"""We therefore compared methods retrospectively,
using the same rotated and reflected spatial minima $S$
for the guarded methods. The original rules on $E$ measure
the cost of enlarging the set.""")
    change(r"""and the absolute coefficient sum is bounded in terms
of $K$.""",r"""and for $\|m\|_\infty\le K$ the absolute coefficient
sum is bounded in terms of $K$.""")
    change('Infimizing over these squares','Infimizing over all such $m$ and unit vectors')
    return s
