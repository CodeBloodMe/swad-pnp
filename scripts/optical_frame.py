"""Whole-frame evaluation without passing the evaluation mask to candidate generation."""
from optical_m45 import read,OUT,IDS,LEVELS,np,json,csv,save
from optical_ccd import load,median
from optical_envelope import W,D,R2
from scipy.ndimage import minimum_filter
from pathlib import Path

axis=R2==1
two=(W>0).sum(1)==2

# Basic supports from a numerical least squares routine can differ by one ulp.
axial=two&np.isclose(W@R2,1)
assert axial.sum()==2
def scores(a,sat,e,border,step=1,phase=0):
    cap=np.where(sat,np.inf,np.maximum(1,a+e))
    lo=a-e
    low=minimum_filter(cap,footprint=np.arange(25).reshape(5,5)!=12)
    # Every positive score or strict ratio > 1 requires lo > min cap.
    keep=lo>low
    keep[:border]=keep[-border:]=False
    keep[:,:border]=keep[:,-border:]=False
    y,x=np.where(keep)
    ids=(step*y+phase//2)*(step*a.shape[1])+step*x+phase%2
    out=[]
    for i in range(0,len(y),4096):
        t=slice(i,i+4096)
        u=np.stack([cap[y[t]+dy,x[t]+dx] for dy,dx in D],1).astype(float)
        q=lo[y[t],x[t]].astype(float)
        ok=np.isfinite(u)
        v=(np.log(q)[:,None]-np.log(np.where(ok,u,1))@W.T)/(W@R2)
        v[(~ok)@(W.T>0)]=-np.inf
        out.append(np.stack([v[:,axial].max(1),v[:,two].max(1),v.max(1),
                   q/np.median(u,axis=1)-1,q/u[:,axis].mean(1)-1],1))
    return ids,np.concatenate(out) if out else np.empty((0,5))

def audit(group,data,mask,s):
    ids=np.concatenate([x for x,y in data])
    sc=np.concatenate([y for x,y in data])
    target=mask.ravel()[ids]
    n=int(mask.sum())
    rho=.5/s**2
    area=int(np.prod(np.array(mask.shape)-32))
    assert len(ids)==len(np.unique(ids))
    print(group,'screened candidates',len(ids),'of',area,flush=True)
    for budget in ('fixed',1000,n):
        full=None
        for j in [2,1,0,3,4]:
            if budget=='fixed' and j>2:continue
            v=sc[:,j]
            if budget=='fixed':sel=v>rho+1e-10
            else:
                order=np.lexsort((ids,-v))
                top=order[v[order]>1e-10][:budget]
                sel=np.zeros(len(ids),bool)
                sel[top]=True
            if full is None:full=sel
            records.append(dict(frame=group,area=area,reference=n,candidates=len(ids),budget=budget,
                method=['axial','pair','full','median','mean'][j],alerts=int(sel.sum()),
                hits=int(np.sum(sel&target)),outside=int(sum(sel&~target)),
                full_only_hits=int(sum(full&~sel&target)),method_only_hits=int(sum(~full&sel&target)),
                full_only_outside=int(sum(full&~sel&~target))))
            if j==1 and budget=='fixed':
                for k in np.where(full&~sel)[0]:
                    disagreements.append(dict(frame=group,y=ids[k]//mask.shape[1],x=ids[k]%mask.shape[1],
                        reference=int(target[k]),pair=sc[k,1],full=sc[k,2],threshold=rho))
    save('optical_frame_metrics',records)
    if disagreements:save('optical_frame_disagreements',disagreements)

def andor():
    c=json.loads((OUT/'optical_ccd.json').read_text())
    p=Path('data/ccd')
    b=median([p/f for f in c['bias']])
    dark=[p/f for f in c['dark']]
    mask=np.minimum(median(dark[::2]),median(dark[1::2]))-b>240
    mask[:16]=mask[-16:]=False
    mask[:,:16]=mask[:,-16:]=False
    assert mask.sum()==4054
    for row in c['results']:
        if row['group']!='all_hot':continue
        raw=load(p/(row['frame']+'.npy'))
        a=raw-b
        e=5*np.sqrt(15**2+np.maximum(a,0)/1.5)+.5
        data=scores(a,raw==65535,e,16)
        audit(row['frame'].split('-')[-2],[data],mask,row['sigma_quantiles'][0])
        assert records[-13]['hits']==row['envelope']

def m45():
    m=json.loads((OUT/'optical_m45.json').read_text())
    mask=np.minimum.reduce([read(i) for i in IDS[:6]])>=10000
    mask[:16]=mask[-16:]=False
    mask[:,:16]=mask[:,-16:]=False
    assert mask.sum()==1459
    for row in m['frames']:
        raw=read(row['frame'])
        data=[]
        for k,level in enumerate(LEVELS):
            a=raw[k//2::2,k%2::2]
            data.append(scores(a,a==level,5*row['noise'][k],8,2,k))
        audit('M45-'+str(row['frame']),data,mask,m['sigma'])
    assert sum(r['hits'] for r in records if r['frame'].startswith('M45') and r['method']=='full' and r['budget']=='fixed')==7390

if __name__=='__main__':
    records,disagreements=[],[]
    andor()
    m45()
