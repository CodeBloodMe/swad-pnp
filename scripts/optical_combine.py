"""Assemble the long IEEE edition. The two input editions stay independent."""
import re
from optical_publication import grid_table
from pathlib import Path

def part(s, start, end=None):
    i = s.index(start)
    return s[i:s.index(end,i) if end else None]

def replace_range(s, start, end, replacement):
    return s.replace(part(s,start,end),replacement+'\n',1)

def read(name):
    return Path('submission/combined',name+'.tex').read_text(encoding='utf-8').strip()+'\n'

def old(name):
    return Path('submission/final/archive','optical_'+name+'.tex').read_text(encoding='utf-8').strip()+'\n'

def section(name):
    return old(name).replace(r'\section{',r'\subsection{',1)

def continuous():
    sharp = re.sub(r'(?<![a-zA-Z])k(?![a-zA-Z])','j',section('sharp'))
    sharp = sharp.replace('Up to $j$ other caps',r'In this subsection only, up to $j$ caps')
    pairs = section('pairs').replace('For $k=0$','For $j=0$')
    adaptive = old('adaptive')
    guard = part(adaptive,r'\topic{Optical protection.',r'\topic{Within-exposure')
    guard = guard.replace(r'If a defensible',r'Let $\widehat\rho$ be a calibration threshold for $\tau$. If a defensible')
    guard = guard.replace('max_w (',r'max_{w\in\mathcal B} (').replace('suffices for every',r'with $r_w=\sum_i w_i\|p_i\|^2$ suffices for every')
    lower = re.sub(r'\\input\{[^}]*\}', '', old('lower'))
    stable = old('stability').split(r'\subsection{From counts')[0]
    stable = stable.replace('The preceding exactness result','The five-neighbor formula')
    stable += r"""
The error formula uses valid lower limits at every site. With
faults, apply it at reliable sites only and separately bound
$|H-P|$ at all other sites. The next result needs exactly this
control. In particular, reducing read noise alone need not
reduce the approximation error due to pixel integration.
"""
    return '\n'.join([read('bridge'),sharp,pairs,guard,lower,stable])

def budgets():
    intro = r"""
\section{A common set of unreliable readings}\label{sec:faults}
On the punctured $5\times5$ square let $H,L$ now denote lifted
upper and lower endpoints. All caps remain valid, and up to $k$
lower readings can be arbitrary nonnegative values. The upper
ceiling $U=\exp H(J)$ in Section~\ref{sec:capmain} uses all
available caps with no upper deletions. The argument $J$
denotes a set of sites, while $H(p)$ denotes a single lifted cap.
The budget $\ell\ge k$ now applies only to lower readings.
"""
    local = part(old('site'), 'For a trial',r'\subsection{A sharp change')
    local = re.sub(r'(?<![a-zA-Z])k(?![a-zA-Z])',lambda _:r'\ell',local)
    local = local.replace(r'\begin{proposition}',read('face')+r'\begin{proposition}',1)
    local = local.replace('Two deletions suffice',r"""After a side is erased its fragments pass because their
only negative cross term involves $-z$ and the corresponding
opposite caps have product at least $z^2$. Two deletions suffice""")
    red = old('redundancy')
    pair = part(red,'It suffices to find seven', 'At most six pairs').replace('It suffices to find','We construct')
    margin = part(red,"Write $(a,b,c',d')$", ' The supremum\nover at most')
    margin = margin.replace('height-two groups','equal-height groups').replace('$1+O(t)$','$j/2+O(t)$').replace('by one in','by $j/2$ in').replace(r'\cosh 1,\sinh 1',r'\cosh(j/2),\sinh(j/2)')
    proof = read('budgets').replace('% PAIR_PROOF',pair.strip()).replace('% MARGIN_PROOF',margin)
    proof = proof.replace('Three of the seven pairs',read('geometry')+r'As shown in Fig.~\ref{fig:sites}, three of the seven pairs')
    return intro+local+proof

def cameras():
    intro = r"""
\section{When do the extra optical constraints change decisions?}
\label{sec:detectors}
The Hubble study compared upper bounds with the center withheld.
The following tests use the continuous model to ask whether a
measured center lower edge exceeds the optical ceiling. They
separate three kinds of evidence. Dark frames identify persistent
hot sites, motion across exposures distinguishes detector coordinates
from stellar plateaus, and temporal masks identify transient events.
These labels cannot be pooled into a single accuracy score.
"""
    andor = replace_range(section('andor'),'For the finite linear',r'\resulttable','The envelope uses individual allowances.\n')
    andor = replace_range(andor,'\\midrule\nFinite LP', r'\bottomrule','')
    andor = andor.replace('Neither approach flagged','The envelope flagged no').replace('no\nany of the','none of the')
    andor = replace_range(andor,'The saturated sites were','Among all','The envelope flagged both saturated sites in each exposure.')
    andor = replace_range(andor,'A numerical residual','Calibration screening','')
    stars = section('m45').replace('Saturated stars and fixed defects on a second detector','Stellar plateaus and persistent detector signals')
    high = section('high').replace('axial limits and $L>',r'axial limits and log contrast $L>')
    high = high.replace('The lower endpoint analysis was\ndeveloped after the main comparison.',r'The conditional screen was developed after the main comparison.')
    lco = old('lco').replace('Original peak comparison','One deletion on seven sequences')
    extra = part(old('site_results'),r'\subsection{Do individual deletions','On the post-service')
    extra = extra.replace(r'Appendix~\ref{sec:lco}','the seven-sequence comparison').replace('New LCO exposures at four deletions','LCO flags and abstentions on 33 additional exposures')
    extra += r"""
\topic{Paired comparison}
The preceding counts compare each rule with the upper-only
ceiling. To isolate the effect of requiring a common deletion
set, we also compared the three rules at the same peaks.
This retrospective comparison includes the 1,434 peaks with
finite results from all three rules. We count a difference
only if it exceeds $10^{-5}$ of the central reading.
The common rule tightened the fragment ceiling on four peaks
and the paired ceiling on 49. Only two peaks improved on
the smaller of the two separate ceilings. The distinction
in Theorem~\ref{thm:sites} was therefore rare in this sample.
The comparison excludes abstentions, which are reported above.
"""
    checks = part(old('site_results'),r'\topic{Numerical and formal checks.}','Lean~4 checks')
    checks += r"""
We also checked the unequal-budget constructions. At
$t=2^{-5},\ldots,2^{-9}$, trial $1+t^2/8$ required exactly
$10-k$ deletions for each $k=0,\ldots,5$ in the specified
ordering of ten sites. On the constant-gap example the trial
$1+1/64$ required $14-k$ for $k=0,\ldots,7$. These finite
checks illustrate the thresholds without establishing the rates.

Lean~4 checks the finite geometry and the two counting steps
for individual deletion. The separate paired proof verifies
the linear estimate through three faults in oriented coordinates,
including cancellation and coefficient bounds for normalized
finite mixtures and their pointwise limits. The unequal-budget
rate theorem, optical transfer and linear programs rely on the
written proofs. The numerical comparisons use floating-point
tests of copositivity. We check the minimum eigenvalue and an
associated eigenvector on each principal face after diagonal
normalization, using a tolerance of $10^{-12}$. A negative
minimum on the nonnegative unit sphere has a positive
eigenvector on its support. In a repeated eigenspace one
can move to a smaller face without changing the minimum.
"""
    return '\n'.join([intro,andor,stars,high,lco,extra,checks])

def combine(s):
    s = s.replace(r'\begin{document}',r"""\colorlet{optics}{accent}
\newcommand{\resulttable}[2]{\begin{table}[!t]\caption{#1}\label{#2}\centering\footnotesize\setlength{\tabcolsep}{3.2pt}\renewcommand{\arraystretch}{1.14}}
\begin{document}""")
    s = replace_range(s,r'\begin{abstract}',r'\end{abstract}','\\begin{abstract}\n'+read('summary'))
    s = replace_range(s,r'\topic{Organization}',r'\section{A sharp limit',r"""
\topic{Information in the neighboring readings}
A positive disturbance can make a reading useless as a lower
limit while preserving it as an upper limit. We study two ways
of using this asymmetry. With calibrated responses, we derive
the optimal ambiguity factor, its sensitivity to calibration
error and its high-flux limit. A second question arises when
calibration changes. Which previous decisions can we preserve
while protecting additional optical profiles? We derive the
smallest extension compatible with superposition and examine
its cost on two Hubble observing programs and a second camera.
With only a Gaussian blur floor,
we ask which combinations of neighboring intervals determine
a tight ceiling. Counting the readings used in common by
several constraints yields three stability regimes on a
punctured square. We separate the precision of these bounds
from the frequency with which they change a decision on camera
data. The accompanying supplement documents the Hubble selection
and sensitivity studies and a separate temporal-mask comparison.
""")
    pos = s.index(r'\section{Discussion}')
    extension=read('extension').replace('% GRID_ROWS',grid_table())
    guard=read('guard')
    s = s[:pos]+guard+read('comparison')+extension+continuous()+budgets()+'\n'+cameras()+'\n'+s[pos:]
    s = s.replace('For the measured stencils the most useful refinement was to solve\nfor feasible mixtures at the observed caps.',r"""The Hubble experiments illustrate a limitation of pointwise
optimality. At fixed optical assumptions, unrestricted optimization
produced tighter deterministic bounds. It also selected filters
that failed on nine measured responses where every member of
the fixed bank passed. Restriction can therefore help transfer
at a measurable cost. The split was used during method development,
and the F814W failure shows why a new band needs its own audit.""")
    s = s.replace(r'\topic{Limits of interpretation}',r"""
For the continuous model, the seven opposite pairs explain why
the same four bad lower readings can affect two rules differently.
A common deletion set preserves more information than optimizing
each family of tests separately. In the additional LCO sample it
improved the ceiling over the fragment rule on very few peaks.
Clusters of transient pixels also made lower constraints
inconsistent. Counting abstentions alongside flags is essential
in this setting.

\topic{Limits of interpretation}""")
    s = replace_range(s,r'\topic{Conclusion}',r'\section*{Data',r"""\topic{Conclusion}
With calibrated responses, the two budgets determine when the
worst-case ambiguity can improve. A particular library can reach
the unrestricted ratio earlier, and a particular measured patch
can still admit a much tighter pointwise bound. With a blur floor,
the sum of the budgets instead controls how many accurate lower
readings remain available to the moment tests. Both analyses
identify a cost of protection. On real exposures that cost
depends on the validity of the optical calibration and the
spatial arrangement of the contaminated pixels. Neither a tight
endpoint nor a rejection alone identifies the physical origin
of a bright reading.
""")
    s = s.replace('identifies which conclusions depend on external data.',r"""describes the finite-library experiments. The combined release
also includes the continuous-model scripts, derived camera tables
and formal proof sources. The Andor, MILAN and LCO observations
are available from their respective archives~\cite{andor,milan,lco}.""")
    s = re.sub(r'\\topic\{([^{}]+)\.\}',r'\\topic{\1}',s)
    s = s.replace('readings;\nmultiple','readings. Multiple').replace('fixed also fails:\nthe maximum','fixed also fails. The maximum')
    s = s.replace('following offset pairs:', 'following offset pairs.')
    s = s.replace(r'grid; Section~',r'grid. Section~')
    s = s.replace('The Hubble study compared upper bounds with the center withheld.',
                  r'The Hubble study in Section~\ref{sec:camera} compared upper bounds with the center withheld.')
    existing = set(re.findall(r'\\bibitem\{([^}]+)\}',s))
    cited = {k for block in re.findall(r'\\cite\{([^}]+)\}',s) for k in block.split(',')}
    refs = dict(re.findall(r'(?m)^\\bibitem\{([^}]+)\} *(.*)$',old('limits')))
    refs['uvis']=r'Space Telescope Science Institute, \href{https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/psf}{WFC3 point spread functions}, UVIS standard PSF libraries. Filter names and file digests accompany the data.'
    refs['boyd']=r'S. Boyd and L. Vandenberghe, \href{https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf}{Convex Optimization}, Cambridge University Press, 2004, Chs.~3 and 5.'
    more = ''.join('\\bibitem{'+k+'} '+refs[k]+'\n' for k in sorted(cited-existing))
    s = s.replace(r'\end{thebibliography}',more+r'\end{thebibliography}')
    # Number references by first citation, including those in the restored sections.
    items = part(s,r'\bibitem{',r'\end{thebibliography}')
    entries = {m[1]:m[0].strip() for m in re.finditer(r'\\bibitem\{([^}]+)\}.*?(?=\\bibitem\{|\Z)',items,re.S)}
    order = dict.fromkeys(k for block in re.findall(r'\\cite\{([^}]+)\}',s) for k in block.split(','))
    s = s.replace(items,'\n'.join(entries[k] for k in order)+'\n')
    labels = re.findall(r'\\label\{([^}]+)\}',s)
    uses = set(re.findall(r'\\(?:eq)?ref\{([^}]+)\}',s))
    labels += re.findall(r'\\resulttable\{[^\n]+\}\{(tab:[^}]+)\}',s)
    assert not uses.difference(labels), uses.difference(labels)
    assert len(set(labels))==len(labels), [k for k in labels if labels.count(k)>1]
    assert r'\input{' not in s
    return s
