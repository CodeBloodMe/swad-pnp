"""Generate a standalone IEEEtran source from the journal manuscript for Tectonic."""
from pathlib import Path
import re
from optical_combine import combine
from optical_rigor import revise
from optical_publication import finalize, supplement, TITLE, SUBTITLE, RUNNING_TITLE

journal = Path('submission/journal')
target = Path('data/columns')
target.mkdir(parents=True,exist_ok=True)
def read(name):
    return (journal/name).read_text(encoding='utf-8')
source = read('article.tex')
source = re.sub(r'\\input\{([^}]+)\}',lambda m:read(m[1]),source)
preamble = r"""\documentclass[10pt,journal,letterpaper]{IEEEtran}
\usepackage{amsmath,amssymb,booktabs,xcolor}
\usepackage{fontspec}
\setmainfont{texgyretermes}[
 Extension=.otf,UprightFont=*-regular,BoldFont=*-bold,
 ItalicFont=*-italic,BoldItalicFont=*-bolditalic]
\usepackage[hidelinks]{hyperref}
\hypersetup{pdftitle={""" + TITLE + ' ' + SUBTITLE + r"""},pdfauthor={Krish}}
\definecolor{accent}{RGB}{0,88,114}
\newtheorem{theorem}{Theorem}
\newtheorem{proposition}[theorem]{Proposition}
\newcommand{\topic}[1]{\par\smallskip\noindent\textit{#1.}\enspace}
\setlength{\emergencystretch}{1em}
"""
source=preamble+source[source.index(r'\title{'):]
source=source.replace(r'\maketitle',r'''\markboth{Image Processing \textperiodcentered\ Manuscript for Review}{''' + RUNNING_TITLE + r'''}
\maketitle''')
source=source.replace('{keywords}','{IEEEkeywords}').replace('{proof}','{IEEEproof}')
source=source.replace(r'\paragraph{',r'\topic{')
source=re.sub(r'\\begin\{MSCcodes\}.*?\\end\{MSCcodes\}', '',source,flags=re.S)
source=source.replace(r'\begin{table}[ht]',r'\begin{table}[t]').replace(r'\begin{table}[t]',r'\begin{table}[!t]\footnotesize\setlength{\tabcolsep}{3pt}\renewcommand{\arraystretch}{1.14}')
source=source.replace(r'\begin{figure}[t]',r'\begin{figure}[!t]\footnotesize\setlength{\tabcolsep}{3pt}')
# Break the long threshold definition and noise limits at mathematical boundaries.
source=source.replace(r'\begin{equation}\label{eq:crit}',r'\begin{equation}\label{eq:crit}\begin{gathered}')
source=source.replace(r'\Gamma\ge \Gamma_{k,\ell}^{*}',r'\Gamma\ge \Gamma_{k,\ell}^{*},\\ \Gamma_{k,\ell}^{*}')
source=source.replace(r'a_{(d-\ell)}/M_k\right)} .',r'a_{(d-\ell)}/M_k\right)} .\end{gathered}')
source=source.replace(r's_i=5\sqrt{|z_i|+\sigma_r^2},\qquad',r'\begin{gathered}s_i=5\sqrt{|z_i|+\sigma_r^2},\\')
source=source.replace(r'h_i=\max(1,z_i+s_i).',r'h_i=\max(1,z_i+s_i).\end{gathered}')
source=source.replace(r'\log v^j),\qquad',r'\log v^j),\quad')
source = revise(finalize(combine(source)))
(target/'optical_supplement.tex').write_text(supplement(preamble,read('supplement.tex')),encoding='utf-8')
(target/'optical_limits.tex').write_text(source,encoding='utf-8')
