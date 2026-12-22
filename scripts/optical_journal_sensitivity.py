"""Independent edge cases and a spatial transfer test for support-wise calibration."""
from optical_budget_tests import fixed,two,load,np
from optical_caps import controls, P, write, rows
from optical_response_minimax import library
from math import exp

def main():
    tie=np.array([[1.,1.],[2.,2.],[2.,8.]])
    h=np.array([1.,4.])
    u=fixed(tie,h,2,1.)
    z=fixed(tie,h,0,1.)
    assert (u,z)==(1.,.5) and two(tie,0,0,1.)==two(tie,0,2,1.)==2.
    tests=[]
    for d in range(2,6):
        for k in range(d):
            for ell in range(k,d+1):
                for gamma in [1.,1.25]:
                    a=np.array([[1.]*d,[1.5]*k+[2.]+[3.*gamma**2]*(d-k-1)])
                    m=two(a,k,ell,gamma)
                    assert m<=2*gamma+1e-8
                    if k+ell>=d-1:assert abs(m-2*gamma)<1e-8
                    else:assert m<2*gamma-1e-8
                    tests.append(dict(d=d,k=k,ell=ell,gamma=gamma,known=m,unrestricted=2*gamma))
    write('boundary',tests)
    print('tie and sharpness',len(tests))
    a=np.concatenate([load(era) for era in ['SM3','SM4']])
    out=[]
    for name,off in [('core',range(-2,2)),('wide',range(-6,7))]:
        v,t=library(a,off)
        w,b,scalar=controls(v)
        for model,level in [('geometric',b),('scalar',scalar)]:
            log_bound=(np.log(t)@w.T+level).min(1)
            out.append(dict(library=name,rule=model,n=len(t),miss=int((log_bound<0).sum()),minimum=exp(log_bound.min())))
    print(out)
    write('transfer',out)
    s=rows(P/'test_stars.csv')
    b=rows(P/'test_bounds.csv')
    strata=[]
    for sat in ('0','1'):
        pairs=[(r,t) for r,t in zip(s,b,strict=True) if r['saturated']==sat]
        for col in ('raw_short','compact','valid'):
            key=np.array([float(r[col]) for r,t in pairs])
            for left in sorted(set(key)) if col=='valid' else ['low','high']:
                selected=key==left if col=='valid' else (key<=np.median(key))==(left=='low')
                res=[(r,t) for (r,t),ok in zip(pairs,selected) if ok]
                ratio=np.array([float(t['u'])/float(t['geo']) for r,t in res])
                rel=np.array([float(t['u'])/float(r['prediction']) for r,t in res])
                strata.append(dict(sat=sat,variable=col,side=left,median=np.median(key),n=len(res),
                    available=np.isfinite(rel).sum(),u_geo=np.median(ratio),u_P=np.nanmedian(rel),p95=np.nanquantile(rel,.95)))
    write('strata',strata)
    print(strata[:4])
if __name__=='__main__':main()
