"""Additional controls calibrated on the same 8 entries of every complete ACS response."""
from optical_response_lp import observations,load,library,np,save,out,csv
from optical_response_minimax import W,I,R2

def run():
    A=np.concatenate([load(e) for e in ['SM3','SM4']])
    rows=[]
    data=observations()
    for name,off in [('core',range(-2,2)),('wide',range(-6,7))]:
        a,b=library(A,off)
        v=np.vstack([a,b])
        w=W[W[:,R2>2].sum(1)==0][:,I]
        scale=(-np.log(v)@w.T).max(0)+1e-10
        rho=(scale/(w@R2[I])).max()
        with (out/f'optical_full_proof_{name}.csv').open() as f:
            filt=np.array([[float(r['x'+str(i)]) for i in range(8)] for r in csv.DictReader(f) if r['rule']=='dual'])
        for frame,y,q,h in data:
            limits=np.log(h)@w.T
            tests={'axial':h[:,R2[I]==1].sum(1)/v[:,R2[I]==1].sum(1).min(),
                   'mean':h.sum(1)/v.sum(1).min(),
                   'geometric':np.exp((limits+scale).min(1)),
                   'gaussian':np.exp((limits+rho*(w@R2[I])).min(1))}
            lp=q>np.concatenate([(h[i:i+1024]@filt.T).min(1) for i in range(0,len(q),1024)])
            for rule,t in tests.items():
                reject=q>t
                assert not (reject&~lp).any()
                rows.append(dict(model=name,rule=rule,frame=frame,hit=(y&reject).sum(),
                                 warn=(~y&reject).sum(),extra=(y&lp&~reject).sum()))
        for rule in tests:
            data1=[r for r in rows if r['model']==name and r['rule']==rule]
            print(name,rule,len(w),sum(r['hit'] for r in data1),sum(r['warn'] for r in data1),
                  min(r['extra'] for r in data1),max(r['extra'] for r in data1))
    save('full_controls',rows)

if __name__=='__main__':run()
