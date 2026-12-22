"""Opposite lower pairs. Test copositivity on every face of a four-dimensional orthant."""
from optical_redundancy import np,D,F,R2,ceilings,save,out,json
from itertools import combinations
neg=np.array([np.where((D==-d).all(1))[0][0] for d in D])
pairs=np.array([(i,j,r,neg[r],d,neg[d],neg[e],e) for i,j,r,d,e in F if d<neg[d] and i<r])
assert len(pairs)==26
group=np.unique(pairs[:,4])

def violation(a):
    # A negative minimum on the positive unit sphere lies in the relative
    # interior of some face, with a same-sign eigenvector there.
    # In a multiple eigenspace one may move to a smaller face.
    tol=1e-12
    bad=(a.min(axis=(1,2)) < -1-tol)
    for n in [3,4]:
        for face in combinations(range(4),n):
            ix=np.flatnonzero(~bad)
            if not len(ix):return bad
            z=a[ix][:,face,:][:,:,face]
            val,vec=np.linalg.eigh(z)
            first=vec[:,:,0]
            bad[ix]|=(val[:,0]<-tol)&((first.min(1)>0)|(first.max(1)<0))
    return bad

def rejected_groups(l,h,center,psd=False):
    assert np.isfinite(l).all() and (h>0).all()
    t=np.broadcast_to(center,(len(l),))
    v=np.zeros((len(l),len(group)),bool)
    for i,j,r,s,d,b,e,f in pairs:
        active=np.isfinite(h[:,[i,j,r,s,e,f]]).all(1)
        u=h[active]
        if not len(u):continue
        a=np.zeros((len(u),4,4))
        for m,n,w in [(0,1,-t[active]),(2,3,-t[active]),(0,2,-l[active,d]),(1,3,-l[active,b]),
                      (0,3,u[:,e]),(1,2,u[:,f])]:
            a[:,m,n]=a[:,n,m]=w
        scale=1/np.sqrt(u[:,[i,j,r,s]])
        a=a*scale[:,None,:]*scale[:,:,None]+np.eye(4)
        v[active,np.searchsorted(group,d)]|=(np.linalg.eigvalsh(a)[:,0]<-1e-12 if psd else violation(a))
    return v

def count(l,h,center,psd=False):
    return rejected_groups(l,h,center,psd).sum(1)

def run():
    # Seven pairs cover every sector, including boundary directions.
    for dx in [0,.25,.5,.75,1.]:
        good=set()
        for i,j,r,s,d,b,e,f in pairs:
            if (D[i]@[dx,1])*(D[r]@[dx,1])>=0:good.add(d)
        assert len(good)>=7
    idx={tuple(x):j for j,x in enumerate(D)}
    rows=[]
    for power in range(3,11):
        t=2.**-power
        delta=t**3
        m=np.cosh(t*D[:,0]+D[:,1])
        l=m-delta
        l[[idx[i,1] for i in (0,1,2)]]=0
        h=(m+delta)[None,:]
        l=l[None,:]
        u,q=ceilings(l,h,0.)
        a,b=1.,float(u[0])
        for _ in range(37):
            mid=(a+b)/2
            if count(l,h,mid)[0]>3:b=mid
            else:a=mid
        rows.append(dict(power=power,delta=delta,fragment=q[0,3]-1,paired=b-1,ratio=(b-1)/delta))
    save('paired_rates',rows)
    slope=float(np.polyfit(np.log([r['delta'] for r in rows[-5:]]),np.log([r['paired'] for r in rows[-5:]]),1)[0])
    assert abs(slope-1)<.03
    rng=np.random.default_rng(4412)
    n=1024
    w=rng.dirichlet(np.ones(2),n)
    v=rng.uniform(-1,1,(n,2,2))
    h=(np.exp(D@v.transpose(0,2,1))*w[:,None,:]).sum(2)
    l=h.copy()
    sel=rng.random(h.shape).argsort(1)[:,:3]
    l[np.arange(n)[:,None],sel]=rng.choice([0.,1e3],(n,3))
    assert np.all(count(l,h,1.)<=3)
    assert np.all(count(l,h,1+1e-6)>3)
    from optical_library import load_grid
    a=load_grid()
    rho=json.loads((out/'optical_library_summary.json').read_text())['joint']['precision']
    z=np.array([a[i,50+y+4*D[:,0],50+x+4*D[:,1]]/a[i,50+y,50+x] for i in range(len(a))
                for y in range(-2,2) for x in range(-2,2)])*np.exp(rho*R2)
    failures=count(z,z,1,True)>0
    bad=count(z,z,1)>3
    info=dict(slope=slope,random=n,groups=len(group),psd_failures=int(failures.sum()),paired_flags=int(bad.sum()))
    print(info)
    (out/'optical_paired_check.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':run()
