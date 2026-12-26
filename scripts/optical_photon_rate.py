"""High-flux illustration for the exact two-profile segment in the manuscript."""
from optical_caps import np,write
def run():
    # Neighbor vectors (c+t,c+2t) with 0<=t<=c.
    rng=np.random.default_rng(14074)
    n=50000
    A=np.sqrt(2/.05)
    records=[]
    for c in (1e3,1e4,1e5,1e6,1e7):
        z=rng.poisson(c*np.array([2,3]),(n,2))+rng.normal(0,5,(n,2))
        root=np.sqrt(np.maximum(z+25,0))
        lo=np.maximum(0,np.maximum(0,root-A)**2-25)
        hi=(root+A)**2-25
        m=hi.min(1)
        h2=np.maximum(m,lo[:,1])
        valid=(m>=lo[:,0])&(h2<=1.5*m)&(h2<=hi[:,1])
        answers=[np.where(valid,2*m-h2,0),np.maximum(0,m)]
        for ell,u,D in zip([0,2],answers,[1,2]):
            q=np.quantile(u/c,.95)
            records.append(dict(c=c,ell=ell,D=D,n=n,miss=int((u<c).sum()),q95=q,scaled=(q-D)*np.sqrt(c)))
            print(records[-1])
    write('rate',records)
if __name__=='__main__':run()
