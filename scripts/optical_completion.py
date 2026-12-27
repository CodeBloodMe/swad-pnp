"""Compute and verify the least monotone, homogeneous, superadditive extension."""
from optical_grid_audit import P,rows,write,prepare,rays,instrument,norm,np,limits,BANDS,json,gzip
from scipy.optimize import linprog
from fractions import Fraction
import sys

class Completion:
    def __init__(self,S,A):
        self.S=S
        self.A=A
        self.active=set(S.argmin(0).tolist()+[int(S.sum(1).argmin())])

    def unit_check(self,h,p,passed):
        """Exact sign at one for the finite binary64 matrices S and A."""
        def exact(v):
            return tuple(Fraction.from_float(float(x)) for x in v)
        def dot(u,v):
            return sum(x*y for x,y in zip(u,v,strict=True))
        def combination(matrix,ids,weights):
            cols=zip(*(exact(matrix[j]) for j in ids),strict=True)
            return tuple(dot(weights,c) for c in cols)
        h=exact(h)
        if passed:
            mass=exact(p['mass'])
            used=combination(self.S,p['ids'],mass)
            r=[x-y for x,y in zip(h,used,strict=True)]
            assert min(r)>=0
            assert sum(mass)+min(dot(exact(a),r) for a in self.A)>=1
        else:
            # Enforce the simplex and both dual inequalities exactly.
            u=exact(p['weight'])
            mix=combination(self.A,p['mix'],[x/sum(u) for x in u])
            w=tuple(map(max,exact(p['filter']),mix))
            response=min(dot(exact(s),w) for s in self.S)
            assert dot(w,h) < (1-Fraction(1,10**8))*min(1,response)

    def solve(self,h):
        assert (h>0).all() and np.isfinite(h).all()
        S,A=self.S,self.A
        scale=h.min()
        x=h/scale
        active=[int((A@x).argmin())]
        for it in range(160):
            i=sorted(self.active)
            n=len(i)
            m=len(active)
            d=len(h)
            mat=np.zeros((n+d,d+m))
            mat[:n,:d]=-S[i]
            mat[n:,:d]=-np.eye(d)
            mat[n:,d:]=A[active].T
            eq=np.r_[np.zeros(d),np.ones(m)]
            fit=linprog(np.r_[x,np.zeros(m)],A_ub=mat,b_ub=np.r_[-np.ones(n),np.zeros(d)],
                        A_eq=eq[None,:],b_eq=[1.],method='highs',
                        options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
            if not fit.success:raise ArithmeticError(fit.message)
            lam=fit.x[d:].clip(0)
            lam/=lam.sum()
            w=np.maximum(fit.x[:d],lam@A[active])
            vals=S@w
            j=int(vals.argmin())
            w*=max(1.,(1+1e-10)/vals[j])
            p=(-fit.ineqlin.marginals[:n]).clip(0)
            ids=np.array(i)[p>0]
            p=p[p>0]
            p/=max(1.,((p@S[ids])/x).max())*(1+1e-11)
            residual=(x-p@S[ids]).clip(0)
            tail=A@residual
            k=int(tail.argmin())
            low=p.sum()+tail[k]
            upper=w@x
            gap=upper/low-1
            if -1e-9<=gap<2e-7:
                sel=np.array(active)[lam>0]
                return dict(ids=ids.tolist(),mass=(p*scale).tolist(),mix=sel.tolist(),weight=lam[lam>0].tolist(),filter=w.tolist())
            changed=False
            if vals[j]<1-1e-9 and j not in self.active:
                self.active.add(j);changed=True
            if k not in active:
                active.append(k);changed=True
            if not changed:raise ArithmeticError((gap,it,vals[j]))
        raise ArithmeticError('iteration limit')

    def check(self,h,p):
        assert all(0<=i<len(self.S) for i in p['ids'])
        assert all(0<=i<len(self.A) for i in p['mix'])
        mass=np.array(p['mass'])
        weight=np.array(p['weight'])
        w=np.array(p['filter'])
        assert (mass>=0).all() and min(weight)>=0 and abs(weight.sum()-1)<1e-10
        assert (self.S@w).min()>=1-1e-10 and (w>=0).all()
        assert np.max(weight@self.A[p['mix']]-w)<1e-9
        r=h-mass@self.S[p['ids']]
        assert r.min()>=-1e-9
        low=mass.sum()+(self.A@np.maximum(r,0)).min()
        high=h@w
        assert -1e-9<=high/low-1<2.01e-7,(high,low)
        return low,high

def test(check=False):
    file=P/'extension_certificates.json.gz'
    saved=json.loads(gzip.decompress(file.read_bytes())) if check else {}
    def assess(key,h,model):
        if not check:saved[key]=model.solve(h)
        lo,hi=model.check(h,saved[key])
        return float(lo),float(hi)
    difficult=rows(P/'grid_failures.csv')
    results=[]; failures=[]; summary=[]
    for band in ['ACS']+BANDS:
        a,digest=instrument(band)
        E,S,X=prepare(a)
        w=rays()
        A=w/norm(E,w)[:,None]
        bank=w/norm(S,w)[:,None]
        model=Completion(S,A)
        models={tuple([True]*8):model}
        cases=[i for i in difficult if i['band']==band]
        missed=0
        for r in cases:
            x=X[int(r['id'])]
            lo,hi=assess(band+'_'+r['id'],x,model)
            assert lo<=float(r['bank'])+1e-8 and hi>=float(r['lower'])-1e-8
            assert lo>=1 or hi<1-1e-8,(lo,hi)
            model.unit_check(x,saved[band+'_'+r['id']],lo>=1)
            assert (float(r['bank'])>=1-1e-8 or hi<1-1e-8)
            missed+=int(hi<1-1e-8)
            failures.append(dict(band=band,id=r['id'],lower=lo,upper=hi))
        print(band,len(cases),missed,flush=True)
        summary.append(dict(band=band,cases=len(cases),miss=missed))
        if band!='ACS':continue
        base=rows(P/'guard_cost_targets.csv')
        for split in ['test','extra']:
            group=[r for r in base if r['split']==split]
            for j,(r,b) in enumerate(zip(group,rows(P/(split+'_stars.csv')),strict=True)):
                assert all(r[k]==b[k] for k in ('visit','x','y'))
                if r['saturated']!='0':continue
                h,_=limits(b)
                mask=np.isfinite(h)
                use=(A[:,~mask]==0).all(1)
                assert use.any()
                if tuple(mask) not in models:
                    models[tuple(mask)]=Completion(S[:,mask],A[use][:,mask])
                lo,hi=assess(split+str(j),h[mask],models[tuple(mask)])
                upper=(bank[use][:,mask]@h[mask]).min()
                assert abs(upper/float(r['guard_bank'])-1)<1e-7
                assert lo/upper<=1+1e-8 and hi/float(r['guard_lp'])>=1-3e-7
                results.append(dict(split=split,**{k:r[k] for k in ('visit','field','x','y')},
                             lp=float(r['guard_lp']),valid=mask.sum(),raw=(A[use][:,mask]@h[mask]).min(),lo=lo,hi=hi,bank=upper,observed=r['observed']))
            part=[t for t in results if t['split']==split]
            assert len(part)==(540 if split=='test' else 1706)
            c=lambda k:np.array([float(t[k]) for t in part])
            print(split,len(part),'versus LP and bank',np.exp(np.median(np.log(c('hi')/c('lp')))),np.exp(np.median(np.log(c('hi')/c('bank')))),
                  'gap',(c('hi')/c('lo')-1).max(),'wins',sum(c('hi')<c('bank')*(1-1e-5)),'below',sum(c('hi')<c('observed')),flush=True)
    assert len(saved)==2246+len(difficult)
    for name,out in [('extension_grid',summary),('extension_misses',failures),('extension_science',results)]:
        if check:
            for actual,record in zip(out,rows(P/(name+'.csv')),strict=True):
                assert all(str(v)==record[k] or np.isclose(float(v),float(record[k]),rtol=1e-8) for k,v in actual.items())
        else:write(name,out)
    if not check:file.write_bytes(gzip.compress(json.dumps(saved,separators=(',',':')).encode(),mtime=0))

if __name__=='__main__':test('--check' in sys.argv)
