"""Independent direct LPs on small measured response sets. All injected writes are synthetic."""
from optical_caps import np, P, rows, write, linprog, combinations, load
from optical_response_minimax import COORD
from itertools import product
from math import comb

def fixed(v,h,ell,gamma):
    # Records are columns in the LP, rows on disk. rho is the scaled allowance.
    d=v.shape[1]
    high=-np.inf
    for f in combinations(range(d),ell):
        i=np.delete(np.arange(d),f)
        a=np.vstack([v.T,-v[:,i].T])
        b=np.r_[h,-h[i]/gamma]
        fit=linprog(-np.ones(len(v)),A_ub=a,b_ub=b,method='highs')
        if not fit.success:
            assert fit.status==2
            continue
        z=fit.x@v
        assert (z<=h+2e-6).all() and (gamma*z[i]>=h[i]-2e-6).all()
        high=max(high,-fit.fun)
    return high

def two(v,k,ell,g):
    # Two nonnegative mixtures, first of unit mass. Eliminate common caps.
    n,d=v.shape
    best=0.
    for G in combinations(range(d),k):
        for F in combinations(range(d),ell):
            a=np.delete(v.T,G,0)
            b=np.delete(v.T,F,0)
            matrix=np.vstack([np.c_[-g*a,a],np.c_[b,-g*b]])
            ans=linprog(np.r_[np.zeros(n),-np.ones(n)],A_ub=matrix,b_ub=np.zeros(len(matrix)),
                 A_eq=np.r_[np.ones(n),np.zeros(n)][None],b_eq=[1.],method='highs')
            assert ans.success
            best=max(best,-ans.fun)
    return best

def main():
    A=load('SM4')
    assert len(A)==20
    r=[]
    for state,(focus,place) in enumerate([(0,0),(10,36),(19,89)]):
        v=np.array([A[focus,place,50+y+4*COORD[:,0],50+x+4*COORD[:,1]] for y,x in product(range(-6,7),repeat=2)],float)
        v=v[:,1:]/v[:,:1]
        assert v.min()>0
        for k in range(8):
            for mag in (1.1,10.,1000.):
                h=v[84]
                u=[]
                for group in combinations(range(8),k):
                    b=h.copy()
                    b[list(group)]*=mag
                    u.append(fixed(v,b,8,1))
                assert min(u)>1-1e-7 and len(u)==comb(8,k)
                r.append(dict(focus=focus,position=place,k=k,magnitude=mag,count=len(u),minimum=min(u),median=np.median(u),maximum=max(u)))
    write('injection',r)
    results=[]
    for k in (0,1):
        # Sharpness family at d=4. Arbitrary independent ratio errors are tested
        # by explicitly expanding all 16 corner profiles of each response.
        p=np.array([[1.]*4,[1.5]*k+[2.]+[3.]*(3-k)])
        for gamma in (1.,1.1,1.25):
            for eps in (0.,.04):
                gain=np.exp(eps)
                z=np.vstack([p*np.exp(eps*np.array(i)) for i in product([-1,1],repeat=4)])
                direct=two(z,k,k,gamma)
                reduced=two(p,k,k,gamma*gain**2)
                assert abs(direct-reduced)<2e-7
                h=np.array([2.,1.7,2.1,2.])
                a=fixed(z,h,k,gamma)
                b=gain*fixed(p,h,k,gamma*gain**2)
                assert a==b or abs(a-b)<1e-6
                results.append(dict(k=k,gamma=gamma,epsilon=eps,direct=direct,reduced=reduced,
                                    point_expanded=a,point_reduced=b))
    write('allowance_test',results)
    print('checked',sum(t['count'] for t in r),'injections and',len(results),'uncertainty tests')
if __name__=='__main__':main()
