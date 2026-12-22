"""Reaggregate the saved LCO table without the raw FITS or third-party packages."""
import csv, json
from pathlib import Path
from collections import defaultdict
out=Path('phase4_final')
with (out/'optical_lco.csv').open() as f: rows=list(csv.DictReader(f))
metrics=list(rows[0])[list(rows[0]).index('area'):]
metrics=[j for j in metrics if j not in ("scale","k","method")]
by=defaultdict(list)
for r in rows: by[(r['scale'],r['k'],r['method'])].append(r)
assert len(by)==24
summary={}
for (s,k,m),group in by.items():
    assert len(group)==len(set(r['exposure'] for r in group))==21
    key=s+'_'+k
    summary.setdefault(key,{})[m]={j:sum(int(r[j]) for r in group) for j in metrics}
    for r in group:
        b=next(x for x in by[s,k,'base'] if x['exposure']==r['exposure'])
        for q in ['cr','other','source','sat']:
            assert int(r[q+'_flags'])==int(b[q+'_flags'])+int(r[q+'_new'])-int(r[q+'_lost'])
            if m=='fallback':assert r[q+'_lost']=='0'
            if m=='robust':assert int(r[q+'_lost'])<=int(r[q+'_skip'])
print('area peaks cr_pixels cr other sources saturated')
print(*list(summary['0.8_5']['base'].values())[:7])
print('settings method cr+ new lost skip other+ source+ sat+')
for k,d in summary.items():
    for m,r in d.items():
        print(k,m,*(r[q] for q in 'cr_flags cr_new cr_lost cr_skip other_flags source_flags sat_flags'.split()))
for name in sorted(set(r['seq'] for r in rows)):
    print(name,*(sum(int(r['cr_flags']) for r in by['0.8','5',m] if r['seq']==name) for m in ['base','robust','fallback','lacosmic']))
(out/'optical_lco_summary.json').write_text(json.dumps(summary,indent=2))

