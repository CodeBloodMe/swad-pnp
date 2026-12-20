"""One reliable neighbor lower limit in a Gaussian optical upper-envelope test."""
import numpy as np
from optical_envelope import D, R2, W

def fragments():
    idx={tuple(v):i for i,v in enumerate(D)}
    for i,p in enumerate(D):
        for j,r in enumerate(D):
            if np.any((p+r)%2) or p[0]*r[1]==p[1]*r[0]:
                continue
            yield i,idx[tuple(-p)],j,idx[tuple((p+r)//2)],idx[tuple((r-p)//2)]
F=np.array(list(fragments()))

def gram(a,b,c,d,e):
    """All inputs are lifted. d lower, others upper. Returns NaN if inconsistent."""
    x=d/np.sqrt(a*c)
    y=np.minimum(1,e/np.sqrt(b*c))
    # Domain checks handled before taking square roots near equality.
    bad=x>1+1e-10
    x=np.minimum(1,x)
    k=x*y+np.sqrt((1-x*x)*(1-y*y))
    return np.where(bad,np.nan,np.sqrt(a*b)*np.where(x>y,k,1.))

def bounds(lo,hi,s):
    """N by 24 arrays in D order. No center information is used."""
    assert np.all(hi>0) and np.all(lo>=0) and np.all(lo<=hi) and s>0
    scale=np.exp(R2/(2*s*s))
    u=hi*scale
    finite=np.isfinite(u)
    v=np.log(np.where(finite,u,1))@W.T
    v[(~finite)@(W.T>0)]=np.inf
    base=np.exp(v.min(1))
    pair=np.exp(v[:,(W>0).sum(1)==2].min(1))
    by_site=np.broadcast_to(base[:,None],hi.shape).copy()
    conflict=np.zeros_like(by_site,bool)
    for i,j,k,d,e in F:
        take=finite[:,i]&finite[:,j]&finite[:,k]
        # Relax both midpoint constraints slightly to avoid spuriously
        # tightening near a correlation of one. This is a numerical guard.
        score=gram(u[take,i],u[take,j],u[take,k],lo[take,d]*scale[d]*(1-2e-13),
                   u[take,e]*(1+2e-13))
        conflict[take,d]|=np.isnan(score)
        by_site[take,d]=np.fmin(by_site[take,d],score)
    # Contradictions must be resolved before interpreting a rejection.
    n=conflict.sum(1)
    first=by_site.min(1)
    second=np.partition(by_site,1,axis=1)[:,1]
    # One invalid midpoint forces that lower measurement to be ignored.
    robust=np.where(n==1,np.where(conflict,np.inf,by_site).min(1),second)
    return dict(pair=pair,base=base,lower=np.where(n==0,first,np.nan),
                robust=np.where(n<=1,robust,np.nan),conflicts=n)

def witness(a,b,c,d,e,p,r):
    """Two positive atoms of the transformed Laplace measure attaining gram()."""
    x=d/np.sqrt(a*c)
    y=e/np.sqrt(b*c)
    if x<=y:x=y=min(y,1.)
    assert 0<x<=1 and 0<y<=1
    z=min(x,y)/2
    probs=np.array([1.,z*z])/(1+z*z)
    t=np.array([-z,1/z])
    A=np.sqrt(a/c)*(x+np.sqrt(1-x*x)*t)
    B=np.sqrt(b/c)*(y+np.sqrt(1-y*y)*t)
    slopes=np.linalg.solve(np.stack([p-r,-p-r])/2,np.log([A,B])).T
    return c*probs*np.exp(-slopes@r),slopes

if __name__=='__main__':
    import json
    from pathlib import Path
    rng=np.random.default_rng(918)
    errors=[]
    for i,j,k,d,e in F:
        for x,y in [(1.,.4),(.8,.8),(.4,1.2),*rng.uniform(.25,.95,(10,2))]:
            a,b,c=np.exp(rng.uniform(-1,1,3))
            m=x*np.sqrt(a*c)
            h=y*np.sqrt(b*c)
            mass,slope=witness(a,b,c,m,h,D[i],D[k])
            vals=np.exp(D[[i,j,k,d,e]]@slope.T)@mass
            np.testing.assert_allclose(vals[:3],[a,b,c],rtol=1e-10)
            assert vals[3]>=m-1e-9 and vals[4]<=h+1e-9 and min(mass)>0
            errors.append(abs(mass.sum()-gram(a,b,c,m,h)))
    assert max(errors)<1e-9
    out=dict(oriented_fragments=len(F),constructions=len(errors),max_absolute_error=max(errors))
    print(out)
    Path('phase4_final/optical_lower_witness.json').write_text(json.dumps(out,indent=2))
