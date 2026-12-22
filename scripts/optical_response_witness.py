"""Check every optical ratio with stored mixture witnesses and give physical single-profile examples."""
from optical_response_minimax import np,load,library,COORD,save
from optical_redundancy import out
import csv

def read(tag):
    with (out/('optical_response_'+tag+'.csv')).open() as f:return list(csv.DictReader(f))

def run():
    A=np.concatenate([load(e) for e in ['SM3','SM4']])
    dual=read('dual')
    rows=read('bank')
    results=[]
    for name,off in [('core',range(-2,2)),('wide',range(-6,7))]:
        train,test=library(A,off)
        n=len(off)**2
        for r in rows:
            if r['model']!=name:continue
            drop=[int(i) for i in r['drop'].split('-') if i]
            good=np.delete(np.arange(8),drop)
            piv=[d for d in dual if d['model']==name and d['index']==r['index'] and d['k']==r['k']]
            w=np.array([float(r['w'+str(j)]) for j in range(8)])
            assert (w>=0).all() and (w[drop]==0).all()
            products=train@w
            assert products.min()>=1
            v=train[[int(d['row']) for d in piv]]
            p,q=np.array([[float(d[k]) for d in piv] for k in ['p','q']])
            assert min(p.min(),q.min())>=0 and abs(p.sum()-1)+abs(q.sum()-1)<1e-10
            t=np.min((q@v)[good]/(p@v)[good])
            assert abs(t-float(r['lower']))<1e-7
            assert abs(products.max()-t)<=2e-6*t
        # Every pair comes from the very same focus and grid position.
        # The (k+1)-st smallest coordinate ratio is achievable by loosening
        # only the k smaller coordinates for the unit-mass scene.
        for split,V in [('cal',train),('test',test)]:
            best={0:-1.,4:-1.}
            for pos,x in enumerate(V.reshape(-1,n,8)):
                # 169 phases in the broad study. Avoid a quadratic search
                # there: use the two diagonals of the phase grid.
                idx=np.arange(n) if name=='core' else np.unique([j*len(off)+i for j in range(len(off))
                    for i in (j,len(off)-j-1)])
                ratio=x[idx,None,:]/x[None,idx,:]
                vals=np.sort(ratio,axis=2)
                for k in [0,4]:
                    i,j=np.unravel_index(vals[:,:,k].argmax(),vals.shape[:2])
                    if vals[i,j,k]<=best[k]:continue
                    t=best[k]=vals[i,j,k]
                    f=pos//45
                    era='SM3' if f<18 else 'SM4'
                    row=dict(model=name,split=split,k=k,ratio=t,era=era,focus=f if f<18 else f-18,
                             position=2*(pos%45)+(split=='test'),dim_phase=idx[i],bright_phase=idx[j])
                    dim=x[idx[i]]
                    bright=x[idx[j]]*t
                    assert (bright>dim+1e-11).sum()<=k
                    for h,(a,b) in enumerate(zip(dim,bright)):
                        row['d'+str(h)]=a
                        row['b'+str(h)]=b
                    best[str(k)]=row
            for k in (0,4):
                results.append(best[str(k)])
                print(name,split,k,best[k],flush=True)
    save('response_single',results)
if __name__=='__main__':run()
