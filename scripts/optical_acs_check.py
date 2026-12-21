"""Check saved ACS experimental data and scaling exponents using the standard library."""
from pathlib import Path
import csv,json,math,statistics
p=Path('phase4_final')
def read(name):
    with (p/f'optical_{name}.csv').open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def total(rows,k):return sum(int(r[k]) for r in rows)
rows=read('acs')
methods=['upper','B3','B4','B5','axial','median']
rates=read('sharp_four')
slopes={}
for k in (3,4):
    v=[r for r in rates if int(r['k'])==k]
    assert len(v)==8
    slopes[k]=statistics.linear_regression([math.log(float(r['delta'])) for r in v[-5:]],
                                          [math.log(float(r['excess'])) for r in v[-5:]]).slope
    assert abs(slopes[k]-(1 if k==3 else 2/3))<.01
keys={(r['field'],r['exposure']) for r in rows}
assert len(keys)==16 and len(rows)==288
summary=read('acs_totals')
assert len(summary)==18
for field,exp in keys:
    group=[r for r in rows if r['field']==field and r['exposure']==exp]
    assert len(group)==18 and {int(r['stamps']) for r in group}=={10}
    for cl in ['cr','other']:
        assert len({r[cl] for r in group})==1
        for scale in ['0.5','0.66688','0.8']:
            g={r['method']:r for r in group if r['width']==scale}
            assert set(g)==set(methods)
            for method,r in g.items():
                f,s,l,b=[int(r[cl+'_'+t]) for t in ['flags','skip','loss','gain']]
                assert f+s<=int(r[cl]) and f==int(g['upper'][cl+'_flags'])+b-l
                if method.startswith('B'):assert l<=s
            assert all(int(g['B3'][cl+'_skip'])>=int(g[m][cl+'_skip']) for m in ['B4','B5'])
            assert int(g['B4'][cl+'_skip'])>=int(g['B5'][cl+'_skip'])
for r in summary:
    group=[v for v in rows if v['width']==r['width'] and v['method']==r['method']]
    assert len(group)==16
    for k in list(r)[2:]:assert total(group,k)==int(r[k])
fields=[]
for field in sorted(set(r['field'] for r in rows)):
    for m in methods:
        g=[r for r in rows if r['field']==field and r['width']=='0.66688' and r['method']==m]
        fields.append(dict(field=field,kind=g[0]['kind'],method=m,exposures=len(g),**{k:total(g,k) for k in list(g[0])[6:]}))
with (p/'optical_acs_fields.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=fields[0])
    w.writeheader()
    w.writerows(fields)
report=dict(log_slopes=slopes,exposures=len(keys),stamps=160,fields=len(fields)//len(methods),rows=len(rows))
(p/'optical_acs_check.json').write_text(json.dumps(report,indent=2)+'\n')
print(report)
