"""Exact minimum number of individual lower readings to remove, at z <= U.
Each opposite pair charges one for a failed joint test and a second only
if both individual sides already reject. Missing tests have no effect.
"""
from optical_paired import np, D, R2, group, neg, pairs, rejected_groups, save
from optical_redundancy import groups, W

def prepare(l,h):
    base,site,bad=groups(l,h)
    # Rejection of a fragment with lower endpoint d when z > site[d],
    # or at every nonnegative trial in case of a detected contradiction.
    site[bad]=-np.inf
    return base,site

def costs(l,h,z,site):
    z=np.broadcast_to(z,(len(l),))
    # site is capped by U. Never use these counts for z>U.
    independent=site<z[:,None]
    left,right=independent[:,group],independent[:,neg[group]]
    joint=rejected_groups(l,h,z)
    first=left|right|joint
    second=left&right
    return np.column_stack([independent.sum(1),joint.sum(1),
                            first.sum(1)+second.sum(1)])

def decisions(l,h,q):
    base,site=prepare(l,h)
    # Include direct fragment tests even when a paired matrix is unavailable.
    zero=costs(l,h,0,site)
    ask=zero.copy()
    idx=np.flatnonzero(q<=base)
    if len(idx):
        ask[idx]=costs(l[idx],h[idx],q[idx],site[idx])
    return base,zero,ask

def ceilings_at(l,h,k,steps=24):
    base,site=prepare(l,h)
    assert np.isfinite(base).all()
    lo=np.zeros((len(l),3))
    hi=np.repeat(base[:,None],3,axis=1)
    invalid=costs(l,h,0,site)>k
    relevant=(costs(l,h,base,site)>k)&~invalid
    # The fragment statistic is available without bisection.
    hi[:,0]=np.partition(site,k,axis=1)[:,k]
    for method in [1,2]:
        ix=np.flatnonzero(relevant[:,method])
        if not len(ix):continue
        for _ in range(steps):
            mid=(lo[ix,method]+hi[ix,method])/2
            bad=costs(l[ix],h[ix],mid,site[ix])[:,method]>k
            hi[ix[bad],method]=mid[bad]
            lo[ix[~bad],method]=mid[~bad]
    hi[invalid]=np.nan
    return np.column_stack([base,hi])

def test():
    from itertools import combinations
    rng=np.random.default_rng(626041)
    cases=24
    h=np.exp(rng.uniform(-.25,.8,(cases,len(D))))
    l=h*rng.uniform(.08,.9,h.shape)
    U,S=prepare(l,h)
    z=rng.uniform(.4,.999,cases)*U
    # Compare all four deletion states in each local group independently.
    def reference(a,b,t):
        _,s=prepare(a,b)
        I=s<t[:,None]
        return rejected_groups(a,b,t)|I[:,group]|I[:,neg[group]]
    union=np.r_[group,neg[group]]
    masks=[[],group,neg[group],union]
    f=[reference(np.where(np.isin(np.arange(len(D)),mask),0,l),h,z) for mask in masks]
    assert not f[3].any()
    computed=costs(l,h,z,S)
    assert np.array_equal(computed[:,2],f[0].sum(1)+(f[1]&f[2]).sum(1))
    # Explicitly search every subset of up to four individual sites on
    # small batches, using directly measured local pass/fail tables.
    assert len(group)==10 and len(set(union))==20
    brute=np.full(cases,5)
    for k in range(5):
        ids=np.array(list(combinations(range(20),k)),int)
        a=np.zeros((len(ids),20),int)
        if k:a[np.arange(len(ids))[:,None],ids]=1
        code=a[:,:10]+2*a[:,10:]
        for i in range(cases):
            success=~np.asarray(f)[:,i][code,np.arange(10)].any(1)
            if np.any(success):brute[i]=min(brute[i],k)
    assert (brute==np.minimum(5,computed[:,2])).all()
    # Test protection on genuine positive mixtures without a two-spot promise.
    N=768
    A=rng.dirichlet(np.ones(6),N)
    v=rng.uniform(-1.25,1.25,(N,6,2))
    M=(A[:,:,None]*np.exp(v@D.T)).sum(1)
    H=M+rng.random(M.shape)*.01
    L=M*(1-.01*rng.random(M.shape))
    ids=rng.random(M.shape).argsort(1)[:,:4]
    L[np.arange(N)[:,None],ids]=10*H[np.arange(N)[:,None],ids]
    U,site=prepare(L,H)
    assert (U>=1-1e-10).all()
    q=costs(L,H,np.ones(N),site)
    assert q[:,2].max()<=4
    rows=[]
    for k in [4,5,6]:
        # At k=4: defeat the two separate rules on the same observation.
        t=2.**(-np.arange(3,10))
        m=np.cosh(t[:,None]*D[:,0]+D[:,1])
        l,h=m-t[:,None]**3,m+t[:,None]**3
        lose=([(0,1),(0,-1),(-1,-2),(0,-2)] if k==4 else
              [(0,1),(1,1),(2,1),(1,-1),(-1,-2)])
        for d in lose[:min(k,5)]:l[:,(D==d).all(1)]=0
        u=ceilings_at(l,h,k,42)
        for i,x in enumerate(t):
            rows.append(dict(k=k,t=x,delta=x**3,upper=u[i,0]-1,fragment=u[i,1]-1,
                             paired=u[i,2]-1,site=u[i,3]-1))
        slopes=[np.polyfit(np.log(t[-5:]**3),np.log(u[-5:,j]-1),1)[0] for j in (1,2,3)]
        print(k,slopes,u[-1]-1)
        if k==4: assert max(slopes[:2])<.71 and abs(slopes[-1]-1)<.01
        else: assert abs(slopes[-1]-2/3)<.02
    save('site_scaling',rows)
    sharp=np.cosh(D@np.array([.25,.75]))[None]
    sl=sharp.copy()
    for d in [(-1,1),(0,1),(1,1),(2,1),(-1,2),(0,2),(1,2)]:
        sl[:,(D==d).all(1)]=0
    U,S=prepare(sl,sharp)
    assert U[0]>1+1/64 and costs(sl,sharp,1+1/64,S)[0,2]<=7
    print('brute counts',brute,'protection',N,'seven-site gap verified')

if __name__=='__main__':test()
