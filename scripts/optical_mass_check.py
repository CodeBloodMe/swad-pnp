"""Exact tangent identities plus direct and noisy quadrature tests."""
from fractions import Fraction as F
from math import comb
from optical_mass import axial,coeff,np,save

def conv(x,y):
    v = [F(0)]*(len(x)+len(y)-1)
    for i,a in enumerate(x):
        for j,b in enumerate(y):
            v[i+j]+=a*b
    return v

def check():
    data=[]
    for r in range(1,9):
        # rational 1/3 < x_i < 3, K = log 3
        C = F(16,3)**r/comb(2*r,r)-1
        for n in [10,1000,10**6]:
            roots=[3-F(i+1,n) for i in range(r)]
            a=[F(1)]
            for x in roots:
                a=conv(a,[-x,1])
            b=conv(a,a)
            norm=sum(abs(v) for v in b)/abs(b[r])-1
            assert norm < C
            for x in roots:
                assert sum(v*x**(j-r) for j,v in enumerate(b))==0
                assert sum(v*(j-r)*x**(j-r) for j,v in enumerate(b))==0
            data.append(dict(r=r,n=n,gradient_l1=float(norm),limit=float(C),fraction=float(norm/C)))
    save('mass_tangent',data)
    rng=np.random.default_rng(510217)
    results=[]
    for K in [.25,1.,1.25,2.]:
        V,R,C=coeff(K)
        assert abs(C-((2*np.cosh(K/2))**4/6-1))<1e-11
        slopes=rng.uniform(-K,K,(1024,2))
        slopes[:100,1]=slopes[:100,0]
        slopes[100:200,1]=slopes[100:200,0]*(1-1e-9)
        weights=rng.dirichlet([1,1],len(slopes))
        y=(weights[:,:,None]*np.exp(slopes[:,:,None]*np.array([-2,-1,1,2]))).sum(1)
        exact=abs(axial(y,K)-1).max()
        assert exact<1e-10
        for delta in [1e-6,.001,.01]:
            h=y+delta*rng.random(y.shape)
            z=axial(h,K)
            shift=axial(h-delta*z[:,None]/2,K)
            err=max(abs(z-1))
            adjusted=max(abs(shift-1))
            assert err<=C*delta+1e-11
            assert adjusted<=C*delta*(1+C*delta)/2+1e-11
            results.append(dict(K=K,delta=delta,exact=exact,raw=err,adjusted=adjusted,
                                 bound=C*delta*(1+C*delta)/2))
    save('mass_numerics',results)
    print(max(r['exact'] for r in results),min(r['fraction'] for r in data if r['n']==10**6))

if __name__=='__main__':
    check()
