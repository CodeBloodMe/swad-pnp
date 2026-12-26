"""Post hoc stronger box allowing independent focus-plane errors, tested on all held-out profiles."""
from optical_noise import *
def run():
    w=rays()
    results=[]
    for band in ['F606W','F435W','F814W']:
        a=cube(band)
        lo=a[:,::2].min((0,1))
        odd=a[:,1::2].reshape(-1,8)
        m=norm(odd,w)
        for sym,v in enumerate([lo,dihedral(lo)]):
            f=w*((1+1e-10)/(v@w.T).min(0))[:,None]
            u=np.hstack([(part@f.T).min(1) for part in np.array_split(odd,240)])
            assert abs((m/(v@w.T).min(0)).min()*(1+1e-10)-u.min())<1e-9
            results.append(dict(band=band,sym=sym,n=len(u),miss=(u<1).sum(),minimum=u.min()))
            print(results[-1],flush=True)
            if band=='F606W':
                lifted=lift(f)
                for split in ['test','extra']:
                    data=[]
                    for r in rows(P/(split+'_stars.csv')):
                        h,_=limits(r)
                        z=np.where(np.isfinite(h),[float(r['v'+str(j)]) for j in range(8)],np.nan)
                        val=evaluate(lifted,z,float(r['read'])).min()
                        data.append(dict(visit=r['visit'],x=r['x'],y=r['y'],sat=r['saturated'],u=val))
                    write(split+'_focus_guard'+str(sym),data)
    write('focus_guard',results)
if __name__=='__main__':run()
