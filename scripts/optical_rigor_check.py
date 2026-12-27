"""Audit numerical threshold decisions from saved bounds without re-fitting.
Run from the repository root with assertions enabled. No raw images required.
"""
import csv, json, math, statistics
from pathlib import Path

P = Path('phase4_final/fields')
def rows(name):
    with (P/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def key(row):
    return tuple(row[n] for n in ('split','visit','x','y'))

def gain(rows, numerator, denominator):
    return -100*math.expm1(statistics.median(math.log(r[numerator]/r[denominator]) for r in rows))

def report():
    if not __debug__:
        raise RuntimeError("Run without -O")
    saved = json.loads((P/'guard_cost_certificates.json').read_text())
    guard = rows('guard_cost_targets')
    geom = rows('geometry_matched')
    science = rows('extension_science')
    matched = {}
    for a,b,c in zip(guard,geom,saved,strict=True):
        assert key(a)==key(b) and a['saturated']==b['saturated']
        if a['saturated']=='0':
            assert min(c['masses'])>=0 and key(a) not in matched
            matched[key(a)] = a, float(b['geom_S']), math.fsum(c['masses'])
    out = {}
    for split in ('test','extra'):
        sample = []
        for row in science:
            if row['split']!=split: continue
            a,g,l = matched.pop(key(row))
            r = {k:float(row[k]) for k in ('lo','hi','lp','observed','bank')}
            assert a['field']==row['field'] and float(a['guard_lp'])==r['lp']
            assert float(a['observed'])==r['observed']
            assert 0<l<=r['lp'] and 0<r['lo']<=r['hi'] and g>0
            assert r['hi']/r['lo']-1<2.1e-7 and r['lp']/l-1<2.1e-7
            sample.append(dict(**r,geom=g,lp_lo=l,field=row['field']))
        stats = dict(n=len(sample))
        for name, n, d, test in [
            ('tighter_bank',('lo','hi'),('bank','bank'),lambda t:t<1-1e-5),
            ('close_lp',('lo','hi'),('lp_lo','lp'),lambda t:t<=1+1e-5),
            ('above_geometry',('lo','hi'),('geom','geom'),lambda t:t>1+1e-5),
            ('below_observed',('lo','hi'),('observed','observed'),lambda t:t<1)]:
            flags=[(test(r[n[0]]/r[d[1]]),test(r[n[1]]/r[d[0]])) for r in sample]
            stats[name]=dict(yes=sum(all(f) for f in flags),unresolved=sum(f[0]!=f[1] for f in flags))
        for d in ('bank','geom'):
            stats[d+'_gain_pct']=[gain(sample,n,d) for n in ('hi','lo')]
        stats['by_field']={}
        for f in sorted(set(r['field'] for r in sample)):
            group=[r for r in sample if r['field']==f]
            stats['by_field'][f]={'n':len(group),**{d:[gain(group,n,d) for n in ('hi','lo')] for d in ('bank','geom')}}
        out[split]=stats
    assert not matched and len(science)==2246
    return out

if __name__=='__main__':
    print(json.dumps(report(),indent=2))
