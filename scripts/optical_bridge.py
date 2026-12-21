"""Numerical bridge between the optical square and the Lean endpoint interface."""
from optical_paired import np, D, pairs, group, count, out, json
from optical_redundancy import ceilings, save
from itertools import product

index = {tuple(x): i for i, x in enumerate(D)}
def family(a, b):
    return [((-2,2),(0,2)), ((-1,2),(1,2)), ((0,2),(2,2)),
            ((-1,1),(1,1)), ((0,1),(2,1)), ((2,0),(2,2)),
            ((-2,1),(0,1)) if 2*a <= b else ((0,1),(2,-1))]

def oriented(p,r):
    return min((p,r),(r,p),(tuple(-np.array(p)),tuple(-np.array(r))),
               (tuple(-np.array(r)),tuple(-np.array(p))))

def bridge():
    rng=np.random.default_rng(11358)
    implemented={oriented(tuple(D[i]),tuple(D[r])) for i,j,r,*_ in pairs}
    assert len(implemented)==26
    worst=0.
    cases=0
    touched=0
    for a,b in [(0.,0.),(0.,1.),(.5,1.),(1.,1.),(.5-1e-10,1.),(.5+1e-10,1.)]+[tuple(sorted(v)) for v in rng.random((128,2))]:
        for flip,s,t in product([False,True],[-1,1],[-1,1]):
            def move(x):
                v=np.array(x)*[s,t]
                return v[::-1] if flip else v
            dv=move([a,b])
            mid=rng.uniform(-.5,.5,2)
            atoms=mid+np.outer([.5,-.5],dv)
            prob=rng.dirichlet([1.,1.])
            M=np.exp(D@atoms.T)@prob
            for u,v in family(a,b):
                p,r=move(u),move(v)
                assert oriented(tuple(p),tuple(r)) in implemented
                x,y=np.sinh(np.array([p,r])@dv/4)
                for A,B in [(1.,0.) if max(x,y)==0 else (y/max(x,y),x/max(x,y)), (1.,rng.random())]:
                    pts=np.array([p,-p,r,-r])
                    w=np.array([A,A,B,B])*np.exp(-pts@mid/2)
                    n=2*(A*A+B*B)
                    coef=w[[0,1,2,3,0,0,1,1,0,0,1,1]]*w[[0,1,2,3,3,3,2,2,2,2,3,3]]/n
                    d,e=(p+r)//2,(p-r)//2
                    ids=[index[tuple(z)] for z in [p,-p,r,-r,e,e,-e,-e,d,d,-d,-d]]
                    signed=M[ids].copy()
                    signed[8:]*=-1
                    val=coef@signed
                    expected=1+4*(A*x-B*y)**2/n
                    worst=max(worst,abs(val-expected))
                    assert coef.min()>=0 and coef.max()<=np.exp(4.)/2+1e-12
                    assert abs(val-expected)<1e-11
                    cases+=1
                    touched+=int(abs(A*x-B*y)<1e-14)
    return dict(squares=cases,contact=touched,max_residual=float(worst))

def limits():
    good=set()
    for i,j,r,s,d,b,e,f in pairs:
        if (D[i]@[1,3])*(D[r]@[1,3])>0:good.add(d)
    assert len(good)==7
    m=np.cosh(D@[.25,.75])
    results=[]
    for delta in [0.,1e-3,1e-5,1e-7,1e-9]:
        h=(m+delta)[None,:]
        low=m-delta
        for d in [(0,1),(1,1)]:
            low[index[d]]=low[index[tuple(-np.array(d))]]=0.
        low=low[None,:]
        top=ceilings(low,h)[0][0]
        for k in [3,4,5]:
            l,u=1.,float(top)
            assert count(low,h,l)[0]<=k
            for _ in range(40):
                z=(l+u)/2
                if count(low,h,z)[0]>k:u=z
                else:l=z
            results.append(dict(delta=delta,budget=k,excess=u-1,upper=top-1))
    assert results[1]['excess']<1e-8 and results[2]['excess']>1e-4
    save('capacity',results)
    return dict(positive_groups=len(good),zero_error=results[:3])
if __name__=='__main__':
    summary=dict(bridge=bridge(),boundary=limits())
    print(summary)
    (out/'optical_bridge.json').write_text(json.dumps(summary,indent=2)+'\n')
