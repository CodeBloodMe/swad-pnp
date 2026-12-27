"""Venue-neutral two-column paper, tables generated from the held-out audits."""
import csv
import re
from pathlib import Path

TITLE='Sharp Optical Bounds for Missing and'
SUBTITLE='Saturated Pixels with Unreliable Neighbors'
RUNNING_TITLE='Sharp Optical Bounds for Missing and Saturated Pixels'
AUTHOR='Krish'

def grid_table():
    path=Path('phase4_final/fields')
    def table(name):
        with (path/(name+'.csv')).open() as f:
            return list(csv.DictReader(f))
    groups=table('grid_summary')
    ext=table('extension_grid')
    body=[]
    assert len(groups)==11
    for i,(r,c) in enumerate(zip(groups,ext,strict=True)):
        assert r['band']==c['band'] and r['lp']==c['cases']
        assert int(r['unresolved'])==int(r['geom'])==int(r['uniform'])==int(r['excluded'])==0
        assert int(r['n'])==(4732 if i else 288990)
        assert int(r['bank'])<=int(c['miss'])<=int(r['lp'])
        if i in [1,7]:body.append(r'\midrule')
        name=r['band'] if i else 'ACS F606W'
        body.append(' & '.join([name,r['raw'],r['lp'],c['miss'],r['bank'],format(float(r['bank_geom']),'.4f')])+r'\\')
    assert [sum(int(r[k]) for r in groups[1:7]) for k in ('lp','bank')]==[29,1]
    assert sum(int(r['miss']) for r in ext[1:7])==1
    return '\n'.join(body)

def bibliography(s):
    changes={
        'Econometrica, 86 (2018).':'Econometrica, 86(2), 655--683 (2018).',
        'arXiv:1707.00808.':'Commun. Pure Appl. Math., 72(6), 1152--1230 (2019).',
        '10 (2016).':'10(2), 3752--3774 (2016).',
        '156 (2018).':'156, 41 (2018).',
        '9 (2021).':'9(4), 1438--1456 (2021).',
        'arXiv:1205.5073.':'IEEE Trans. Autom. Control, 59(6), 1454--1467 (2014).',
        'physical constraints}.':'physical constraints}, IEEE Trans. Inf. Theory, 61(8), 4458--4474 (2015).',
        '37 (2009).':'37(5A), 2278--2300 (2009).',
        '11 (2017).':'11(3), 1671--1710 (2017).',
        '112 (2000).':'112, 703--710 (2000).',
        '133 (2007).':'133, 1658--1672 (2007).',
        'arXiv:2111.01091.':'J. Instrum., 17, P10013 (2022).',
        '113 (2001).':'113, 1420--1427 (2001).',
        '889 (2020).':'889, 119 (2020).',
        'A Theoretical Study}. Preprint.':'A Theoretical Study}. Inf. Inference, 10(1), 161--193 (2021).',
    }
    for old,new in changes.items():s=s.replace(old,new)
    return s

def finalize(s):
    s=re.sub(r'\\title\{.*?\}\s*\\author\{[^}]*\}',lambda _:r'\title{'+TITLE+r'\\'+SUBTITLE+'}\n'+r'\author{'+AUTHOR+'}',s,count=1,flags=re.S)
    s=s.replace('Image Processing \\textperiodcentered\\ Manuscript for Review','Krish \\textperiodcentered\\ '+RUNNING_TITLE)
    s=s.replace(r'Outside this model class, decisions are treated as infeasible rather'+'\nthan guaranteed.','A false premise can invalidate the decision.')
    s=s.replace('programming duality, and feasible-set formulation are classical tools;\nour contribution','programming duality and feasible-set formulation are classical tools. Our contribution')
    s=s.replace('This gives $r\\le D+O(\\eta)(\\|u\\|_1+\\|v\\|_1)$. There are only',r"""To see the constant, let $M$ and $m$ be the largest and
smallest entries of $V$ and $R=3\gamma M/(2m)$. Then $r\le R$.
The first residual is at most $\eta\gamma M$ and the second
at most $2\eta\gamma RM$. Dual feasibility gives
\[
 r\le D+\eta\gamma M(\|u\|_1+2R\|v\|_1).
\]
There are only""")
    s=s.replace('Table~\\ref{tab:pairednew} shows the cost of transfer protection.',
                r"""Table~\ref{tab:pairednew} uses the pooled median of paired log
ratios, exponentiated. For GO-14074 this gives 0.9418 for
$\U/B$. The primary statistic of 0.9413 gives each field equal
weight and first takes a median within each field.""")
    s=s.replace('in detector array order:', 'in detector array order.')
    s=s.replace('the complete selection rules.',r'the complete selection rules in Section~II.')
    s=s.replace('(see the supplement)',r'(supplement, Section~II-D)')
    s=s.replace('the fixed bank passed. Restriction can therefore help transfer',
        'the fixed bank passed. The intermediate extension preserved the old\\nceiling and missed just one of these profiles. Restriction can help transfer'.replace('\\n','\n'))
    s=s.replace(r'The guarantee assumes positive response ratios',r'The finite-library guarantee assumes positive response ratios')
    s=s.replace('The proofs,\nsource material, code and conclusions require review and approval by\nthe authors before submission.',
                'The numerical checks, proof scope and dependence on external data are documented in the accompanying materials.')
    s=s.replace('the focus libraries and the original observing teams for the data.',
                'the focus libraries, the WFC3 team for its standard response products,\\nand the original observing teams for the data.'.replace('\\n','\n'))
    s=s.replace('In the additional LCO sample it\nimproved the ceiling over the fragment rule on very few peaks.',
                r'In the additional LCO sample it improved on both separate bounds at just two comparable peaks.')
    s=s.replace(r'\begin{thebibliography}',r'\IEEEtriggeratref{15}'+'\n'+r'\begin{thebibliography}')
    return bibliography(s)

def supplement(preamble,source):
    body=source[source.index(r'\begin{document}'):]
    with Path('phase4_final/fields/grid_summary.csv').open() as stream:
        rows=list(csv.DictReader(stream))
    table=[]
    for i,r in enumerate(rows):
        if i in (1,7):table.append(r'\midrule')
        cells=['ACS F606W' if not i else r['band'],r['positions']]
        cells.extend(format(float(r[k+'_median']),'.3f') for k in ['uniform','bank','geom'])
        table.append(' & '.join(cells)+r'\\')
    last=Path('submission/combined/grid_supplement.tex').read_text(encoding='utf-8')
    body=body.replace(r'\end{document}',last.replace('% MEDIAN_ROWS','\n'.join(table))+'\n'+r'\end{document}')
    body=body.replace(r'\sum_j\left(\sqrt',r'\begin{gathered}\sum_j\left(\sqrt')
    body=body.replace(r'-1\right),\qquad',r'-1\right),\\')
    body=body.replace(r'{T s_j}\right).',r'{T s_j}\right).\end{gathered}')
    body=body.replace(r'\begin{table}[ht]',r'\begin{table}[!t]\footnotesize\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.14}')
    body=body.replace(r'\maketitle',r'\markboth{Krish \textperiodcentered\ Supplementary Material}{'+RUNNING_TITLE+'}\n'+r'\maketitle')
    title=r'\title{Supplementary Material\\'+TITLE+r'\\'+SUBTITLE+'}\n'+r'\author{'+AUTHOR+'}\n'
    return preamble.replace('pdftitle={','pdftitle={Supplementary Material. ')+title+body
