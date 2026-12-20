"""Sharp optical upper envelope on a 5x5 stencil, allowing a lost upper limit."""
import itertools
import numpy as np

D = np.delete(np.indices((5,5)).reshape(2,-1).T-2,12,axis=0)
R2 = (D*D).sum(1)

def supports():
    # Extreme points of the barycentric-weight polytope in R^2.
    for n in [2,3]:
        for ids in itertools.combinations(range(len(D)), n):
            a=np.vstack([D[list(ids)].T,np.ones(n)])
            w,_,rank,_=np.linalg.lstsq(a,[0,0,1],rcond=None)
            if rank==n and min(w)>1e-9 and np.max(abs(a@w-[0,0,1]))<1e-9:
                row=np.zeros(len(D))
                row[list(ids)]=w
                yield row
W=np.stack(list(supports()))

def upper(u,s):
    """Rows are batches of positive neighbor caps. Infinity denotes clipping.
    Return exact envelopes with zero and at most one arbitrary bad cap.
    """
    u=np.atleast_2d(u)
    assert s>0 and np.all(u>0)
    finite=np.isfinite(u)
    v=(np.log(np.where(finite,u,1))+R2/(2*s*s))@W.T
    v[(~finite)@(W.T>0)]=np.inf
    j=v.argmin(1)
    base=v.min(1)
    robust=base.copy()
    # Deleting any index outside one minimizing support leaves its value intact.
    for i in range(len(D)):
        take=W[j,i]>0
        if take.any():
            robust[take]=np.maximum(robust[take],v[take][:,W[:,i]==0].min(1))
    return np.exp(base),np.exp(robust)

if __name__=='__main__':
    from scipy.optimize import linprog
    rng=np.random.default_rng(1212)
    for j in range(64):
        s=rng.uniform(.55,2.5)
        u=np.exp(rng.normal(size=24))
        u[rng.random(24)<.25]=np.inf
        got=upper(u,s)
        values=[]
        for i in range(-1,24):
            ok=np.isfinite(u)&(np.arange(24)!=i)
            res=linprog([-1,0,0],A_ub=np.c_[np.ones(ok.sum()),D[ok]],
                        b_ub=np.log(u[ok])+R2[ok]/(2*s*s),bounds=(None,None))
            assert res.status in (0,3)
            values.append(np.inf if res.status==3 else np.exp(-res.fun))
        np.testing.assert_allclose(np.ravel(got),[values[0],max(values)],rtol=1e-8)
    print(len(W),'supports, 64 exhaustive deletion tests passed')
