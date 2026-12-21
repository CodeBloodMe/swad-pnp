"""A constructive counterexample to the sufficiency of log-convex interpolation."""
import numpy as np,csv
from pathlib import Path
from optical_lower import D,R2,bounds
def test():
    rows=[]
    for a in [.5,.65,.8,1.,1.25,1.5,2.]:
        rho=3*a
        s=1/np.sqrt(2*rho)
        for c in [.8,.9]:
            f=c*np.cosh(D@np.array([a,3*a]))*np.exp(-rho*R2)
            assert max(f)<1
            for bits in [0,8,10,12,14,16]:
                step=1./(2**bits-1) if bits else 0
                y=step*np.rint(f/step) if bits else f
                for extra in ([0,.001,.015] if bits==12 else [0]):
                    e=step/2+extra
                    out=bounds(np.maximum(y-e,0)[None],(y+e)[None],s)
                    x,t,z=(float(out[k][0]) for k in ['base','lower','robust'])
                    if not bits:
                        np.testing.assert_allclose([x,t,z],[c*np.cosh(a),c,c],rtol=1e-7)
                    assert t>=c-1e-8
                    rows.append(dict(a=a,width=s,truth=c,bits=bits,extra=extra,original=x,one_lower=t,
                                     discard_one=z,white_lower=1-e,separation=int(z<1-e<=x)))
    with Path('phase4_final/optical_separation.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(len(rows),'cases passed')
if __name__=='__main__':test()
