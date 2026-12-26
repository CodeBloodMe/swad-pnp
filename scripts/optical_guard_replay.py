"""Verify saved guard LP bounds. Also test all 200 known failures without restricting directions."""
from optical_guard_cost import P,Model,np,json,rows,write,limits,cube,dihedral,floors

def check(S,h,p,value):
    good=np.isfinite(h)
    w=np.array(p['w'])
    mass=np.array(p['masses'])
    assert np.min(w)>=0 and np.min(mass)>=0 and not w[~good].any()
    lo=mass.sum()
    hi=w[good]@h[good]
    assert abs(hi/value-1)<1e-8 and (S@w).min()>=1-1e-9
    assert ((mass@S[p['ids']])/h).max()<=1+1e-9
    assert -1e-9<=hi/lo-1<2e-7
    return hi/lo-1

def replay():
    allv=cube('F606W')
    S=dihedral(floors(allv[:,::2]))
    odd=allv[:,1::2].reshape(-1,8)
    model=Model(S)
    cases=[]
    for row in rows(P/'box_misses.csv'):
        i=int(row['id'])
        z,p=model.upper(odd[i])
        gap=check(S,odd[i],p,z)
        cases.append(dict(id=i,value=z,lower=sum(p['masses']),gap=gap))
    assert len(cases)==200
    print('fixed failures',sum(x['value']<1-1e-8 for x in cases),'minimum',min(x['value'] for x in cases),flush=True)
    write('guard_cost_failures',cases)
    samples=rows(P/'test_stars.csv')+rows(P/'extra_stars.csv')
    cert=json.loads((P/'guard_cost_certificates.json').read_text())
    gaps=[]
    for star,p,r in zip(samples,cert,rows(P/'guard_cost_targets.csv'),strict=True):
        assert all(star[k]==r[k] for k in ('visit','x','y'))
        gaps.append(check(S,limits(star)[0],p,float(r['guard_lp'])))
    assert len(gaps)==2296
    print('checked',len(gaps),'largest gap',max(gaps))
    write('guard_cost_replay',[dict(n=len(gaps),maxgap=max(gaps),under=sum(x['value']<1-1e-8 for x in cases),minimum=min(x['value'] for x in cases))])

if __name__=='__main__':replay()
