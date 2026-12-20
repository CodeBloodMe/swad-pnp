"""Verify group definitions, saved counts, ordering and repeated-coordinate structure."""
from pathlib import Path
import json,csv
p=Path('phase4_final')
def rows(k):
    with (p/('optical_m45_'+k+'.csv')).open() as f:return list(csv.DictReader(f))
sites=rows('sites')
scores=rows('scores')
cr=rows('cr')
counts=json.loads((p/'optical_m45_comparison.json').read_text())
def key(r):return tuple(r[k] for k in ['frame','y','x'])
def top(r,k):return int(r[k])==(65534,65528,65528,65534)[int(r['phase'])]
assert len(set(map(key,sites)))==len(sites)
for a,b,c in zip(sites,scores,cr,strict=True):
    assert key(a)==key(b)==key(c)
    assert int(a['robust'])<=int(a['envelope'])
    assert int(a['pair'])==int(a['envelope'])
    assert float(a['critical'])==float(b['critical'])
    a['psf_cr']=int(c['psf_cr'])
    a['cert']=int(b['certificate'])
    a['scores']=b
groups={'persistent':lambda r:int(r['star'])<0,'stable_top':lambda r:top(r,'min_ref'),
        'top':lambda r:top(r,'raw') and int(r['star'])<0,'star':lambda r:int(r['star'])>=0}
report={}
for k,select in groups.items():
    g=[r for r in sites if select(r)]
    m=counts['groups'][k]
    assert len(g)==m['n'] and sum(r['cert'] for r in g)==m['certified']
    assert all(sum(int(r[t]) for r in g)==v for t,v in m['fixed'].items())
    assert all(sum(float(r['scores'][t])>counts['thresholds'][t] for r in g)==v for t,v in m['reference'].items())
    if k in ['persistent','stable_top']:
        assert len(set(key(r)[1:] for r in g))*6==len(g)
    report[k]={'n':len(g),'psf_cr':sum(r['psf_cr'] for r in g),'tracks_or_sites':len(set(r['star'] if k=='star' else key(r)[1:] for r in g))}
report['star_tracks_flagged_by_lacosmic']=len(set(r['star'] for r in sites if int(r['star'])>=0 and int(r['lacosmic'])))
print(report)
(p/'optical_m45_checks.json').write_text(json.dumps(report,indent=2))
