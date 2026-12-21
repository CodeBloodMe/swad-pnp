"""Audit the four new fields and aggregate counts without treating peaks as independent."""
import csv, json, math
from pathlib import Path
from statistics import quantiles
P=Path('phase4_final')
def read(k):
    with (P/('optical_'+k+'.csv')).open() as f:return list(csv.DictReader(f))
def save(k,rows):
    with (P/('optical_'+k+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
def total(g,k):return sum(int(r[k]) for r in g)
a=read('new_camera')
stars=read('new_camera_stars')
sites=sorted(set(r['site'] for r in a))
scales=['0.8','0.6','1.0']
methods='upper one two three fallback axial median lacosmic'.split()
assert len(sites)==4 and len(a)==192 and len(set(r['frame'] for r in a))==8
assert len(set(r['sha256'] for r in a))==4
assert not set(r['training'] for r in a).intersection(r['frame'] for r in a)
columns=list(a[0])[list(a[0]).index('peaks'):]
for site in sites:
    b=[r for r in a if r['site']==site]
    st=[r for r in stars if r['site']==site]
    assert len(st)==int(b[0]['fits'])
    assert all(r['exposure']==b[0]['training'] and float(r['rms'])<.04 for r in st)
    if len(st)>=10:
        assert math.isclose(quantiles([float(r['width']) for r in st],n=20,method='inclusive')[0],float(b[0]['width']))
    for plane in ['1','2']:
        p=[r for r in b if r['plane']==plane]
        assert len({(r['scale'],r['method']) for r in p})==len(p)==24
        for key in columns[:5]+['width','training','frame','sha256','fits']:
            assert len({r[key] for r in p})==1
        for scale in scales:
            g={r['method']:r for r in p if r['scale']==scale}
            for m in methods:
                r=g[m]
                assert int(r['cr_flags'])==int(g['upper']['cr_flags'])+int(r['cr_new'])-int(r['cr_lost'])
                for x,y in [('cr_flags','cr'),('repeat_flags','sources'),('other_flags','other'),('saturated','sources')]:
                    assert 0<=int(r[x])<=int(r[y])
                if m in ['one','two','three']:assert int(r['cr_lost'])<=int(r['cr_skip'])
                if m=='fallback':assert int(r['cr_lost'])==0 and r['cr_new']==g['two']['cr_new']
                if m!='lacosmic':
                    for label in ['hit','repeat','unmarked']:assert 0<=int(r[label+'50'])<=int(r[label+'100'])<=100
            assert int(g['one']['cr_skip'])>=int(g['two']['cr_skip'])>=int(g['three']['cr_skip'])
rows=[]
for scale in scales:
    for m in methods:
        for site in ['all']+sites:
            g=[r for r in a if r['method']==m and r['scale']==scale and site in ['all',r['site']]]
            row=dict(site=site,scale=scale,method=m)
            row.update({k:total(g,k) if g[0][k] else '' for k in columns})
            rows.append(row)
            if site=='all' and scale=='0.8':print(m,*[row[k] for k in columns])
save('new_camera_totals',rows)
paired=read('paired_camera')
assert len(paired)==24
for r in paired:
    ref,=[q for q in a if q['site']==r['site'] and q['plane']==r['plane'] and q['scale']=='0.8' and q['method']=='three']
    assert r['fragment']==ref[r['label']+'_flags']
    assert int(r['paired'])==int(r['fragment'])+int(r['gained'])-int(r['lost'])
    assert int(r['paired'])+int(r['skips'])<=int(r['n'])
summary=[dict(label=k,**{key:total([r for r in paired if r['label']==k],key) for key in list(paired[0])[3:]}) for k in ('cr','other','repeat')]
save('paired_totals',summary)
print(summary)
grid=read('library')
pair=read('paired_library')
assert len(grid)==len(pair)==896
for x,y in zip(grid,pair):
    assert all(x[k]==y[k] for k in ['position','dy4','dx4'])
    assert float(x['upper'])<=float(x['joint'])<=float(y['precision'])
data=json.loads((P/'optical_paired_library.json').read_text())
for split in ['train','test']:
    u=[float(y['precision']) for x,y in zip(grid,pair) if x['split']==split]
    assert len(u)==448 and sum(z>data['precision'] for z in u)==data[split]['after']
print('checks passed')
