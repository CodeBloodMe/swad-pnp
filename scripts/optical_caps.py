"""Pointwise upper envelopes with reusable dual certificates, in detector units."""
from optical_response_minimax import np, W, R2, I, load, library, linprog
from optical_field_fetch import rows, write, P
from itertools import combinations
from time import perf_counter
import json
from pathlib import Path
import sys

def grid():
    A=np.concatenate([load(e) for e in ('SM3','SM4')])
    return np.vstack(library(A,range(-6,7)))

def controls(v):
    w=W[(W[:,R2>2]==0).all(1)][:,I]
    b=(-np.log(v)@w.T).max(0)+1e-10
    r2=w@R2[I]
    return w,b,(b/r2).max()*r2

def limits(r):
    a=np.array([float(r['v'+str(j)]) for j in range(8)])
    ok=np.array([int(r['dq'+str(j)])==0 for j in range(8)])&np.isfinite(a)
    if int(r['saturated']):ok &= (np.array([-1,0,1,-1,1,-1,0,1])!=0)
    assert ok.sum()==int(r['valid'])
    err=5*np.sqrt(abs(a)+float(r['read'])**2)
    return np.where(ok,np.maximum(1,a+err),np.inf),np.where(ok,np.maximum(0,a-err),0)

def geometric(h,ctrl):
    w,b,rho=ctrl
    use=(w[:,~np.isfinite(h)]==0).all(1)
    lhs=w[use]@np.log(np.where(np.isfinite(h),h,1))
    return [np.exp(np.min(lhs+j[use],initial=np.inf)) for j in [b,rho]]

class Model:
    def __init__(self,v):
        self.v=v
        self.active=np.unique(np.r_[v.argmin(0),v.argmax(0),v.sum(1).argmin(),v.sum(1).argmax()])
    def upper(self,h):
        good=np.isfinite(h)
        if not good.any():return np.inf,{}
        scale=h[good].min()
        for step in range(90):
            fit=linprog((h[good]/scale),A_ub=-self.v[self.active][:,good],
                 b_ub=-np.ones(len(self.active)),method='highs',
                 options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
            if not fit.success:raise ArithmeticError(fit.message)
            w=np.zeros(8)
            w[good]=np.maximum(fit.x,0)
            support=self.v@w
            j=int(support.argmin())
            if support[j]<1-1e-8:
                assert j not in self.active
                self.active=np.r_[self.active,j]
                continue
            w*= (1+1e-10)/support[j]
            p=np.maximum(0,-fit.ineqlin.marginals)*scale
            ids=self.active[p>0]
            p=p[p>0]
            p/=max(1.,((p@self.v[ids])/h).max())*(1+1e-11)
            value=w[good]@h[good]
            assert 0<=value/p.sum()-1<2e-7
            return value,dict(w=w.tolist(),ids=ids.tolist(),masses=p.tolist(),iterations=step+1)
        raise ArithmeticError('separation did not converge')

def run(split):
    start=perf_counter()
    v=grid()
    w=controls(v)
    model=Model(v)
    table,cert=[],[]
    x=rows(P/f'{split}_stars.csv')
    begin=perf_counter()
    for t in x:
        h,l=limits(t)
        geo,gauss=geometric(h,w)
        u,p=model.upper(h)
        assert u<=(1+1e-6)*geo and geo<=(1+1e-7)*gauss
        cert.append(p)
        slack=np.sort(h/np.where(l>0,l,np.nan))
        table.append(dict(visit=t['visit'],x=t['x'],y=t['y'],sat=t['saturated'],u=u,geo=geo,
                    gaussian=gauss,slack0=slack[-1],slack1=slack[-2]))
    write(split+'_bounds',table)
    (P/(split+'_proofs.json')).write_text(json.dumps(cert,separators=(',',':'))+'\n')
    print(split,len(x),'preparation',begin-start,'fit',perf_counter()-begin,'active',len(model.active))
    for status in ['0','1']:
        part=[(a,b) for a,b in zip(x,table) if a['saturated']==status]
        if not part:continue
        print(status,len(part),'median U/ref',np.median([b['u']/float(a['prediction']) for a,b in part]),
              'geo',np.median([b['geo']/float(a['prediction']) for a,b in part]))
if __name__=='__main__':run(sys.argv[1])
