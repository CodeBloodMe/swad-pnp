"""Pointwise best response envelope and replayable certificates, no use of labels in construction."""
from optical_response_minimax import np,load,library,I,save,Path,linprog,hashlib,csv
from optical_redundancy import out
from optical_universal_check import read
from optical_response_minimax import I,W,R2

def observations():
    samples=[]
    for path in sorted(Path('data/acs/site_transfer').glob('*.npy')):
        a=np.load(path,allow_pickle=False)
        z=a[:,4:]
        err=5*np.sqrt(abs(z)+25)
        samples.append((path.stem,a[:,3]>0,np.maximum(z[:,0]-err[:,0],0),
                        np.maximum(z[:,1:]+err[:,1:],1)[:,I]))
    assert len(samples)==16
    return samples

def certify(v,bank,r):
    # Each r row contains h/q or the guarded version. A single v <= r proves
    # feasibility. A nonnegative w, v w >= 1 on the entire library, r w < 1
    # proves exclusion. Cache both types and resolve difficult rows by LP.
    act=np.unique([np.argmin(v@w) for w in bank])
    A=v[act]
    assert A.min()>0
    def cover(x,a):
        ok=np.zeros(len(x),bool)
        for t in a:
            ok |= (x>=t).all(1)
        return ok
    def exclude(x,B):
        return np.concatenate([np.min(x[i:i+1024]@B.T,axis=1)<1-1e-9
                              for i in range(0,len(x),1024)])
    reject=exclude(r,bank)
    unsure=np.flatnonzero(~reject)
    unsure=unsure[~(r[unsure]>=A[0]).all(1)]
    unsure=unsure[~cover(r[unsure],A)]
    print('initial unresolved',len(unsure),len(act),flush=True)
    proofs=[]
    for j in act:
        proofs.append(dict(id=int(j),rule='sample',**{f'x{i}':b for i,b in enumerate(v[j])}))
    for row in bank:
        proofs.append(dict(id=-1,rule='dual',**{f'x{i}':b for i,b in enumerate(row)}))
    while len(unsure):
        i=unsure[0]
        for _ in range(200):
            A=v[act]
            fit=linprog(r[i],A_ub=-A,b_ub=-np.ones(len(A)),method='highs',
                        options={'dual_feasibility_tolerance':1e-9,'primal_feasibility_tolerance':1e-9})
            if not fit.success:raise ArithmeticError(fit.message)
            p=np.maximum(-fit.ineqlin.marginals,0)
            p/=p.sum()
            y=p@A
            if (y<=r[i]).all():
                cuts=cover(r[unsure],[y])
                terms=' '.join(str(j)+'='+repr(float(t)) for j,t in zip(act,p) if t>0)
                proofs.append(dict(id=terms,rule='mixture',**{f'x{j}':x for j,x in enumerate(y)}))
                break
            w=np.maximum(fit.x,0)
            z=v@w
            ix=z.argmin()
            w*= (1+1e-10)/z[ix]
            if r[i]@w<1-1e-9:
                cuts=r[unsure]@w<1-1e-9
                reject[unsure[cuts]]=True
                proofs.append(dict(id=-1,rule='dual',**{f'x{j}':x for j,x in enumerate(w)}))
                break
            assert ix not in act,(i,fit.fun,z[ix])
            act=np.append(act,ix)
        else:raise ArithmeticError('constraint generation')
        assert cuts[0]
        unsure=unsure[~cuts]
        if len(proofs)%200==0:print('left',len(unsure),flush=True)
    return reject,proofs


def run():
    data=observations()
    rows=read('bank')
    q=np.concatenate([a[2] for a in data])
    h=np.vstack([a[3] for a in data])
    r=h/np.maximum(q[:,None],1e-20)
    A=np.concatenate([load(e) for e in ['SM3','SM4']])
    totals=[]
    for name,off in [('core',range(-2,2)),('wide',range(-6,7))]:
        v,t=library(A,off)
        bank=np.array([[float(x['w'+str(i)]) for i in range(8)] for x in rows if x['model']==name])
        # Refitting the physical model after spatial validation. Normalize all
        # starting filters against the complete calibration grid.
        v=np.vstack([v,t])
        outer=W[W[:,R2>2].sum(1)==0][:,I]
        rho=((-np.log(v)@outer.T)/(outer@R2[I])).max()+1e-10
        print('full width',name,(2*rho)**-.5,flush=True)
        bmin=np.min(np.stack([(v[i:i+2048]@bank.T).min(0) for i in range(0,len(v),2048)]),0)
        bank=bank*((1+1e-10)/bmin)[:,None]
        decision,proofs=certify(v,bank,np.vstack([r,r*np.exp(.025)]))
        save('full_proof_'+name,proofs)
        for e,flags in zip([0,.025],np.split(decision,2)):
            pos=0
            for key,y,_,_ in data:
                z=flags[pos:pos+len(y)]
                pos+=len(y)
                g=q[pos-len(y):pos]>np.exp(((np.log(h[pos-len(y):pos])+rho*R2[I])@outer.T).min(1))
                if not e:assert not (g&~z).any()
                totals.append(dict(model=name,e=e,frame=key,gauss=(g&y).sum(),g_warn=(g&~y).sum(),rho=rho,cr=y.sum(),hit=(y&z).sum(),warn=(~y&z).sum(),other=(~y).sum()))
            print(name,e,sum(x['hit'] for x in totals[-16:]),sum(x['warn'] for x in totals[-16:]),len(proofs),flush=True)
        save('full_science',totals)
if __name__=='__main__':run()
