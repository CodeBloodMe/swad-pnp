"""Check sharp fixed-width cap gap, exact center and finite precision loss."""
from pathlib import Path
import csv,json
import numpy as np
from optical_lower import bounds,D,gram
from optical_envelope import R2
from scipy.optimize import linprog
out=Path('phase4_final')
def save(name,rows):
    with (out/('optical_twospot_'+name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)

def radius(n,s,c):
    i,j=np.indices((n+1,n+1)).reshape(2,-1)[:,1:]
    h=(i*i+j*j)/(2*s*s)-np.log(c)
    return np.min((h+np.log1p(np.sqrt(-np.expm1(-2*h))))/(i+(n+1)*j))

def small(lo,hi,s):
    # Four possible lower sites, opposite diagonal upper endpoints.
    idx={tuple(d):i for i,d in enumerate(D)}
    scale=np.exp(R2/(2*s*s))
    u=hi*scale
    l=lo*scale
    tests=[]
    for d in [(0,1),(0,-1),(1,0),(-1,0)]:
        def val(e):
            p,r=np.subtract(d,e),np.add(d,e)
            return gram(u[:,idx[tuple(p)]],u[:,idx[tuple(-p)]],u[:,idx[tuple(r)]],
                        l[:,idx[d]]*(1-2e-13),u[:,idx[e]]*(1+2e-13))
        tests.append(np.minimum(val((d[1],d[0])),val((-d[1],-d[0]))))
    return np.sort(tests,axis=0)[1]

def numerical():
    rng=np.random.default_rng(271051)
    stats=[]
    for s in [.57,.8,1.,1.5,2.]:
        n=2400
        c=rng.uniform(.4,.98,n)
        prob=rng.uniform(.01,.99,n)
        center=rng.uniform(-1.75,1.75,(n,2,2))
        center[:100,:,1]=center[:100,:1,1]
        center[100:200,0]=center[100:200,1]
        slopes=center/s**2
        M=np.sum(np.exp(D@slopes.transpose(0,2,1))*np.c_[prob,1-prob][:,None,:],axis=2)*c[:,None]
        f=M*np.exp(-R2/(2*s*s))
        keep=f.max(1)<1
        c,f,M=c[keep],f[keep],M[keep]
        val=small(f,f,s)
        assert np.isfinite(val).all() and np.all(val>=c-1e-8)
        assert np.max(val-c)<2e-5
        # Independent primal LP for the best log-affine upper-only extension.
        for row,truth in zip(M[:50],c[:50]):
            lp=linprog([-1,0,0],A_ub=np.column_stack([np.ones(24),D]),b_ub=np.log(row),bounds=(None,None))
            assert lp.success and truth-1e-7<=np.exp(-lp.fun)<=truth*np.cosh(radius(2,s,truth))+1e-7
        for bits,t in [(0,0),(12,0),(12,.001),(12,.015)]:
            h=1/(2**bits-1) if bits else 0
            y=h*np.rint(f/h) if bits else f
            e=h/2+t
            lo,hi=np.maximum(y-e,0),np.where(y>=1,np.inf,y+e)
            res=bounds(lo,hi,s)
            base=res['base']
            robust=res['robust']
            if not bits:
                limit=c*np.cosh(np.array([radius(2,s,x) for x in c]))
                assert np.all(base<=limit+1e-8)
                assert np.max(np.abs(robust-c))<2e-5
            assert np.all(robust>=c-1e-8) and np.all(robust<=base+1e-8)
            stats.append(dict(s=s,bits=bits,extra=t,n=len(c),max_exact_3x3_slack=max(val-c),
                median_robust_slack=np.median(robust-c),p95_robust_slack=np.quantile(robust-c,.95),
                upper_flags=int(sum(base<1-e)),robust_flags=int(sum(robust<1-e))))
    save('random',stats)
    print('retained',sum(r['n'] for r in stats if not r['bits']),'maximum error',max(r['max_exact_3x3_slack'] for r in stats))

def grid():
    rows=[]
    for n in [1,2,3,4,8]:
        U=np.indices((2*n+1,2*n+1)).reshape(2,-1).T-n
        U=U[(U!=0).any(1)]
        for s in [.5,.57,.8,1.,1.25,1.5,2.]:
            for c in [.6,.8,.9,.95,.99,.999]:
                m=radius(n,s,c)
                logM=np.log(c)+np.log(np.cosh(U@np.array([1,n+1])*m))
                assert abs(np.max(logM-(U**2).sum(1)/(2*s*s)))<1e-10
                lp=linprog([-1,0,0],A_ub=np.column_stack([np.ones(len(U)),U]),b_ub=logM,bounds=(None,None))
                b=c*np.cosh(m)
                assert lp.success and abs(np.exp(-lp.fun)-b)<1e-8
                rows.append(dict(n=n,s=s,c=c,slope=m,max_upper=b,can_pass_white=int(b>=1)))
    save('grid',rows)
    print('LP extrema',len(rows))

if __name__=='__main__':
    grid()
    numerical()
