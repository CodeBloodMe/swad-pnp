"""At most k unreliable lower sites. All remaining upper limits stay in force."""
import os
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:
    os.environ[key]='1'
from optical_lower import D,R2,F,W,gram
import csv,json
import numpy as np
from pathlib import Path
out=Path('phase4_final')
def save(name,rows):
    with (out/('optical_'+name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
def groups(l,h,guard=2e-13):
    """Lifted intervals. Store one minimal bound for each distinct lower site."""
    fin=np.isfinite(h)
    z=np.log(np.where(fin,h,1))@W.T
    z[(~fin)@(W.T>0)]=np.inf
    base=np.exp(z.min(1))
    site=np.broadcast_to(base[:,None],h.shape).copy()
    bad=np.zeros_like(site,bool)
    for i,j,k,d,e in F:
        take=fin[:,i]&fin[:,j]&fin[:,k]
        b=gram(h[take,i],h[take,j],h[take,k],l[take,d]*(1-guard),h[take,e]*(1+guard))
        bad[take,d]|=np.isnan(b)
        site[take,d]=np.fmin(site[take,d],b)
    return base,site,bad
def ceilings(l,h,guard=2e-13):
    base,site,bad=groups(l,h,guard)
    # A contradictory group is mandatory to remove and sorts before any valid bound.
    rank=np.sort(np.where(bad,-np.inf,site),axis=1)
    rank[rank==-np.inf]=np.nan
    return base,rank
def rules(lo,hi,s):
    scale=np.exp(R2/(2*s*s))
    values=[]
    for i in range(0,len(lo),1024):
        sl=slice(i,i+1024)
        b,t=ceilings(lo[sl]*scale,hi[sl]*scale)
        values.append(np.column_stack((b,t[:,1:4],np.where(np.isnan(t[:,2]),b,t[:,2]))))
    return np.vstack(values)
def test():
    from itertools import combinations
    from optical_stability import window
    rng=np.random.default_rng(314921)
    n=96
    l=rng.uniform(0,2,(n,24))
    h=l+rng.uniform(.1,1,l.shape)
    h[::3,0]=np.inf
    s=1.6
    b,t=window(l,h,s,2)
    v=rules(l,h,s)
    np.testing.assert_allclose(v[:,0],b)
    np.testing.assert_allclose(v[:,1],t,equal_nan=True)
    b,site,bad=groups(l*np.exp(R2/(2*s*s)),h*np.exp(R2/(2*s*s)))
    for k in (1,2,3):
        result=np.full(n,-np.inf)
        for drop in combinations(range(24),k):
            keep=np.ones(24,bool)
            keep[list(drop)]=False
            result=np.maximum(result,np.where(bad[:,keep].any(1),-np.inf,site[:,keep].min(1)))
        result[result==-np.inf]=np.nan
        np.testing.assert_allclose(v[:,k],result,equal_nan=True)
    # The first k distinguished sites get spurious zero lower limits.
    # The maximizing deletion is allowed to remove another k distinct sites.
    keys={tuple(d):i for i,d in enumerate(D)}
    special=[keys[i,1] for i in (0,1,2)]
    rows=[]
    for power in range(3,13):
        a=2.**-power
        eps=a**3
        m=np.cosh(a*D[:,0]+D[:,1])
        for k in (1,2,3):
            low=m-eps
            low[special[:k]]=0
            base,stat=ceilings(low[None],(m+eps)[None],0.)
            excess=stat[0,k]-1.
            assert excess>=.999*eps
            rows.append(dict(power=power,h=a,delta=eps,faults=k,excess=excess,linear=excess/eps,
                             two_thirds=excess/a**2,upper=base[0]-1))
    save('redundancy_rates',rows)
    slopes={}
    for k in (1,2,3):
        g=[r for r in rows if r['faults']==k][-5:]
        slopes[k]=float(np.polyfit(np.log([r['delta'] for r in g]),np.log([r['excess'] for r in g]),1)[0])
    print('exponents',slopes)
    assert max(abs(slopes[i]-1) for i in (1,2))<.02 and abs(slopes[3]-2/3)<.02
    # Actual k faults, both suppressed and raised, including forced contradictions.
    n=4096
    nu=rng.uniform(-1,1,(n,2,2))
    w=rng.uniform(.05,.95,(n,1))
    m=(np.exp(D@nu.transpose(0,2,1))*np.c_[w,1-w][:,None,:]).sum(2)
    report=[]
    for k in [1,2,3]:
        ids=rng.random((n,24)).argsort(1)[:,:k]
        for raised in (False,True):
            low=m.copy()
            low[np.arange(n)[:,None],ids]=1e3 if raised else 0
            _,r=ceilings(low,m)
            err=r[:,k]-1
            assert np.all(err>=-1e-8)
            if k<=2:assert np.max(err)<1e-5
            report.append(dict(faults=k,raised=raised,n=n,maximum=float(err.max()),mean=float(err.mean())))
    (out/'optical_redundancy_check.json').write_text(json.dumps(dict(exhaustive_patches=96,slopes=slopes,random=report),indent=2))
if __name__=='__main__':test()
