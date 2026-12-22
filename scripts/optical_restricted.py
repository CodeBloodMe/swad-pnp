"""One-loose-neighbor sensitivity on real patches at the working noise allowance.
Generate columns and certify each of the eight possible dropped lower constraints.
"""
from optical_caps import P, rows, write, limits, np, json, grid, linprog
from time import perf_counter

def fit(v,active,h,gamma,j):
    keep=np.delete(np.arange(8),j)
    # Scale the entire patch. This keeps LP coefficients comparable.
    scale=h.min()
    b=np.r_[h,-h[keep]/gamma]/scale
    for iteration in range(100):
        s=v[active]
        A=np.vstack((s.T,-s[:,keep].T))
        sol=linprog(-np.ones(len(s)),A_ub=A,b_ub=b,method='highs')
        phase=int(sol.success)
        if not phase:
            assert sol.status==2
            sol=linprog(np.r_[np.zeros(len(s)),1.],A_ub=np.column_stack((A,np.r_[np.zeros(8),-np.ones(7)])),b_ub=b,method='highs')
            assert sol.success
        a=np.maximum(-sol.ineqlin.marginals,0)
        w=a[:8].copy()
        w[keep]-=a[8:]
        dots=v@w
        ix=int(dots.argmin())
        if dots[ix]<phase-2e-7:
            assert ix not in active
            active.append(ix)
            continue
        correction=max(0.,phase-dots[ix])+1e-10
        # Every profile is strictly positive. Repair any roundoff violation.
        a[:8]+=correction / lower_sum
        upper=a@b
        if phase:
            mass=sol.x
            assert min(mass)>=-1e-8 and (A@mass<=b+2e-7).all()
            assert abs(upper-mass.sum())<2e-4
            return upper*scale,dict(dual=a.tolist(),ids=np.asarray(active)[mass>0].tolist(),
                                     weights=(scale*mass[mass>0]).tolist(),feasible=True)
        assert upper<0
        return -np.inf,dict(dual=a.tolist(),feasible=False)
    raise RuntimeError('column generation')

def run():
    global lower_sum
    v=grid()
    lower_sum=v.sum(1).min()
    stars=rows(P/'test_stars.csv')
    bounds=rows(P/'test_bounds.csv')
    proof=json.loads((P/'test_proofs.json').read_text())
    # Fixed exploratory sample, first complete unsaturated target per field.
    chosen={}
    for r,z,p in zip(stars,bounds,proof):
        if int(r['valid'])==8 and r['saturated']=='0':
            chosen.setdefault(r['visit'],(r,z,p))
    assert len(chosen)==12
    active=sorted(set(sum([p['ids'] for p in proof],[])+v.argmax(0).tolist()))
    out,cert=[],[]
    for key,(r,z,p) in chosen.items():
        h,l=limits(r)
        gamma=float(z['slack1'])
        start=perf_counter()
        answers=[fit(v,active,h,gamma,j) for j in range(8)]
        u=max(a for a,b in answers)
        base=float(z['u'])
        assert u<=base*(1+1e-4)
        t=dict(visit=key,x=r['x'],y=r['y'],gamma=gamma,universal=base,
               restricted=u,ratio=u/base,valid=sum(b['feasible'] for _,b in answers),
               observed=r['observed'],prediction=r['prediction'],seconds=perf_counter()-start)
        print(key,t['ratio'],t['valid'],flush=True)
        out.append(t)
        cert.append([b for a,b in answers])
    write('restricted',out)
    (P/'restricted_proofs.json').write_text(json.dumps(cert,separators=(',',':'))+'\n')
    verify(v,out,cert)

def verify(v,out,cert):
    stars=rows(P/'test_stars.csv')
    for t,cs in zip(out,cert,strict=True):
        row,=[r for r in stars if all(str(r[k])==str(t[k]) for k in ('visit','x','y'))]
        h,_=limits(row)
        valid=[]
        for j,c in enumerate(cs):
            a=np.array(c['dual'])
            idx=np.delete(np.arange(8),j)
            w=a[:8].copy()
            w[idx]-=a[8:]
            assert a.min()>=0 and (v@w).min()>=int(c['feasible'])-1e-11
            upper=h@a[:8]-h[idx]@a[8:]/float(t['gamma'])
            if not c['feasible']:
                assert upper<0
                continue
            p=np.array(c['weights'])
            y=p@v[c['ids']]
            assert p.min()>=0 and (y<=h*(1+1e-6)).all()
            assert (y[idx]*float(t['gamma'])>=h[idx]*(1-1e-6)).all()
            assert abs(upper/p.sum()-1)<1e-5
            valid.append(upper)
        if valid:assert abs(max(valid)/float(t['restricted'])-1)<1e-8
        else:assert float(t['restricted'])==-np.inf
    print('all supports replayed',len(cert)*8)
if __name__=='__main__':run()
