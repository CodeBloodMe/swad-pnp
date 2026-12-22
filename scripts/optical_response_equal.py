"""Equal-library comparison for the Gaussian operating point and pointwise program."""
from optical_response_lp import observations,certify,load,library,np,save,out,csv
from optical_response_minimax import I,W,R2
from optical_universal_check import read

def run():
    data=observations()
    q=np.concatenate([r[2] for r in data])
    h=np.vstack([r[3] for r in data])
    y=np.concatenate([r[1] for r in data])
    w=W[W[:,R2>2].sum(1)==0][:,I]
    radii=w@R2[I]
    def req(v):
        return np.max((-np.log(v)@w.T)/radii,1)
    crit=req(h/np.maximum(q,1e-20)[:,None])
    A=np.concatenate([load(e) for e in ['SM3','SM4']])
    rows=[]
    for name,off in [('core',range(-2,2)),('wide',range(-6,7))]:
        v,t=library(A,off)
        rho=req(v).max()+1e-10
        test=req(t)
        with (out/f'optical_lp_proof_{name}.csv').open() as f:
            filters=np.array([[float(r['x'+str(i)]) for i in range(8)] for r in csv.DictReader(f) if r['rule']=='dual'])
        for prec in [.5/.66688**2,rho]:
            flag=crit>prec
            good=np.concatenate([(h[i:i+1024]@filters.T).min(1) for i in range(0,len(h),1024)])<q
            if prec==rho:assert not (flag&~good).any()
            rows.append(dict(model=name,rule='fixed' if prec!=rho else 'calibrated',width=(2*prec)**-.5,
                             train_fail=(req(v)>prec).sum(),test_fail=(test>prec).sum(),
                             n=len(t),hit=(flag&y).sum(),warn=(flag&~y).sum(),
                             gain=(good&~flag&y).sum(),loss=(flag&~good&y).sum()))
            print(rows[-1],flush=True)
        save('lp_equal',rows)
        flags,proofs=certify(v,filters,np.vstack([t,t*np.exp(.025)]))
        save('lp_profiles_'+name,proofs)
        for e,fail in zip([0,.025],np.split(flags,2)):
            rows.append(dict(model=name,rule='point' if e==0 else 'point_guard',width='',train_fail=0,
                             test_fail=fail.sum(),n=len(fail),hit='',warn='',gain='',loss=''))
            print(rows[-1],flush=True)
        save('lp_equal',rows)
if __name__=='__main__':run()
