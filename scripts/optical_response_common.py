"""Check when a worst-case pair also respects a budget on the competing scene."""
from optical_universal_check import read, np, load, library, save


def run():
    A = np.concatenate([load(e) for e in ['SM3','SM4']])
    dual = read('dual')
    bank = read('bank')
    records = []
    for name, off in [('core',range(-2,2)),('wide',range(-6,7))]:
        v,_ = library(A,off)
        for k in range(8):
            rows = [r for r in bank if r['model']==name and int(r['k'])==k]
            best = max(rows,key=lambda r:float(r['lower']))
            group = [r for r in dual if r['model']==name and int(r['k'])==k and r['index']==best['index']]
            p,q = np.array([[float(d[f]) for d in group] for f in ['p','q']])
            m = v[[int(d['row']) for d in group]]
            x,y = (q/q.sum())@m, (p/p.sum())@m
            ratio = float(best['lower'])
            upper = max(float(r['upper']) for r in rows)
            h = np.maximum(x,ratio*y)
            gx,gy = h/x,h/(ratio*y)
            # At a tiny positive tolerance both scenes must pass by direct comparison.
            gamma = 1.00000001
            g = np.flatnonzero(gx>gamma)
            f = np.flatnonzero(gy>gamma)
            assert len(g)<=k and ratio<=gamma*upper
            print(name,k,ratio,len(g),len(f),gy.max(),flush=True)
            records.append(dict(model=name,k=k,index=best['index'],ratio=ratio,upper=gamma*upper,
                                gamma=gamma,n1=len(g),n2=len(f),both=int(len(f)<=k),
                                **{f'a{i}':t for i,t in enumerate(gx)},
                                **{f'b{i}':t for i,t in enumerate(gy)}))
    save('response_common',records)


if __name__ == '__main__':
    run()
