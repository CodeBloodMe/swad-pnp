"""Simultaneous shot/read intervals and nested Gram tests in electron units."""
import numpy as np
from scipy.special import ndtri
from scipy.stats import beta
from optical_lower import D, F, W, R2, gram

def intervals(y,read,N,step=0.,bias=False,alpha=.05,left=False,right=False):
    # N simultaneous sites. Bias is the median of ten independent zero frames.
    assert N>=1 and 0<alpha<1 and read>=0 and step>=0
    t=np.log((4 if bias else 2)*N/alpha)
    padding=t/3+step/2
    if bias:
        p=beta.ppf(alpha/(4*N),5,6)
        padding+=-read*ndtri(p)+step/2
    def root(z,sign):
        return z+t+sign*np.sqrt(np.maximum(0,t*t+2*t*(z+read**2)))
    low=np.where(left | (y<=padding),0,np.maximum(0,root(y-padding,-1)))
    # If the inverted set is empty the positive floor is a conservative extension.
    high=np.where(right,np.inf,np.maximum(1e-10,root(y+padding,1)))
    assert np.all(low<=high)
    return low,high

def window(lo,hi,s,n,guard=2e-13):
    # If a lower site is incompatible with any tested fragment, it must be dropped.
    assert n in (1,2) and s>0
    keep=(np.abs(D)<=n).all(axis=1)
    w=W[~(W[:,~keep]>0).any(1)]
    scale=np.exp(R2/(2*s*s))
    h=hi*scale
    finite=np.isfinite(h)
    z=np.log(np.where(finite,h,1))@w.T
    z[(~finite)@(w.T>0)]=np.inf
    base=np.exp(z.min(1))
    site=np.broadcast_to(base[:,None],hi.shape).copy()
    bad=np.zeros(hi.shape,bool)
    for i,j,k,d,e in F[keep[F].all(axis=1)]:
        ix=finite[:,i]&finite[:,j]&finite[:,k]
        b=gram(h[ix,i],h[ix,j],h[ix,k],lo[ix,d]*scale[d]*(1-guard),h[ix,e]*(1+guard))
        bad[ix,d]|=np.isnan(b)
        site[ix,d]=np.fmin(site[ix,d],b)
    count=bad.sum(1)
    second=np.partition(site,1,axis=1)[:,1]
    ceiling=np.where(count==0,second,np.where(count==1,np.where(bad,np.inf,site).min(1),np.nan))
    return base,ceiling

def tests(lo,hi,s):
    rows=[]
    for m in range(0,len(lo),1024):
        sl=slice(m,m+1024)
        b3,t3=window(lo[sl],hi[sl],s,1)
        b5,t5=window(lo[sl],hi[sl],s,2)
        assert np.all(b5<=b3*(1+1e-9))
        assert np.all((t5<=t3*(1+1e-9))|np.isnan(t5)|np.isnan(t3))
        rows.append(np.column_stack([b3,t3,b5,t5,np.where(np.isnan(t5),b5,t5)]))
    return np.vstack(rows)
names=['upper3','gram3','upper5','gram5','fallback5']
