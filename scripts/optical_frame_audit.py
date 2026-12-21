"""Audit the margins and neighborhood reliability of the original gains."""
from optical_m45 import OUT,np,json,csv,save,read,IDS
from optical_ccd import load,median
from optical_lower import bounds,D
from pathlib import Path
from collections import Counter
def table(key):
    with (OUT/('optical_'+key+'.csv')).open() as f:return list(csv.DictReader(f))
def count(rows,cols):return {k:sum(int(r[k]) for r in rows) for k in cols.split()}
c=json.loads((OUT/'optical_ccd.json').read_text())
p=Path('data/ccd')
b=median([p/f for f in c['bias']])
dark=[p/f for f in c['dark']]
darkmin=np.minimum(median(dark[::2]),median(dark[1::2]))-b
out={}
dis=table('frame_disagreements')
assert len(dis)==91 and all(r['frame'].startswith('C') for r in dis)
for r in dis:r['min_dark']=float(darkmin[int(r['y']),int(r['x'])])
save('optical_frame_margins',dis)
extra=np.array([r['min_dark'] for r in dis if not int(r['reference'])])
out['off_mask_extra']=dict(n=len(extra),quartiles=np.percentile(extra,[25,50,75]).tolist(),
                           above120=int(sum(extra>120)),above200=int(sum(extra>200)))
a=[r for r in dis if int(r['reference'])]
assert len(a)==9
y,x=np.array([(int(r['y']),int(r['x'])) for r in a]).T
r=next(r for r in c['results'] if r['group']=='all_hot' and 'C125' in r['frame'])
raw=load(p/(r['frame']+'.npy'))
s=r['sigma_quantiles'][0]
v=raw-b
e=5*np.sqrt(15**2+np.maximum(v,0)/1.5)+.5
q=v[y,x]-e[y,x]
u=np.stack([(v[y+i,x+j]+e[y+i,x+j]) for i,j in D],1).astype(float)
assert all((raw[y+i,x+j]<65535).all() for i,j in D)
for scale,delta in [(1,0),(.99,0),(.95,0),(.9,0),(1,1),(1,5)]:
    z=bounds(np.zeros_like(u),u+delta,s*scale)
    gap=q-delta-z['base']
    for row,g in zip(a,gap):row[f'margin_{scale}_{delta}']=g
    out[f'survive_{scale}_{delta}']=int(sum(gap>0))
save('optical_frame_nine',a)
cases=table('lower_cases')
for prefix,mask in [('C',darkmin>240),('M45-',np.minimum.reduce([read(t) for t in IDS[:6]])>=10000)]:
    step=1 if prefix=='C' else 2
    g=[r for r in cases if int(r['conflicts']) and r['group'].startswith(prefix)]
    y,x=np.array([(int(r['y']),int(r['x'])) for r in g]).T
    out[prefix+'conflicts']=dict(n=len(g),with_mapped_neighbor=int(sum(np.any([mask[y+i*step,x+j*step] for i,j in D],axis=0))))
records=table('frame_metrics')
for prefix in ['C','M45-']:
    g=[r for r in records if r['frame'].startswith(prefix)]
    out[prefix]={}
    for t in sorted({(r['budget'],r['method']) for r in g}):
        a=[r for r in g if (r['budget'],r['method'])==t]
        out[prefix]['_'.join(t)]=count(a,'area candidates reference alerts hits outside full_only_hits method_only_hits')
sim=table('lower_sim')
for delta in ['0','0.001','0.015']:
    out['sim_'+delta]=count([r for r in sim if r['group'].split('_')[1]==delta and r['label']=='overwrite'],'n base lower robust lower_extra robust_extra')
(OUT/'optical_frame_summary.json').write_text(json.dumps(out,indent=2))
print({k:v for k,v in out.items() if k not in ['C','M45-']})
for k in ['C','M45-']:print(k,{t:r['hits'] for t,r in out[k].items()})
