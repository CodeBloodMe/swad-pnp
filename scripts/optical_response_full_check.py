"""Independent replay without fitting LPs. Verify actual optical explanations and separating filters."""
from optical_response_lp import np,observations,load,library,out,csv,save
from optical_response_minimax import I,W,R2

def run():
    data=observations()
    h=np.vstack([a[3] for a in data])
    q=np.concatenate([a[2] for a in data])
    key=np.concatenate([np.full(len(a[1]),a[0]) for a in data])
    y=np.concatenate([a[1] for a in data])
    A=np.concatenate([load(e) for e in ['SM3','SM4']])
    fixed=q>np.exp(((np.log(h)+R2[I]/(2*.66688**2))@W[:,I][W[:,R2>2].sum(1)==0].T).min(1))
    with (out/'optical_full_science.csv').open() as f:original=list(csv.DictReader(f))
    rows=[]
    for name,off in [('core',range(-2,2)),('wide',range(-6,7))]:
        v,t=library(A,off)
        v=np.vstack([v,t])
        filters=[]
        examples=[]
        with (out/f'optical_full_proof_{name}.csv').open() as f:
            for row in csv.DictReader(f):
                a=np.array([float(row[f'x{i}']) for i in range(8)])
                if row['rule']=='dual':
                    assert min(a)>=0
                    filters.append(a)
                elif row['rule']=='sample':
                    examples.append(v[int(row['id'])])
                else:
                    terms=[z.split('=') for z in row['id'].split()]
                    p=np.array([float(t[1]) for t in terms])
                    assert min(p)>=0 and abs(sum(p)-1)<1e-12
                    b=(p/p.sum())@v[[int(t[0]) for t in terms]]
                    assert np.max(abs(a-b))<1e-10
                    examples.append(b)
        B=np.stack(filters)
        X=np.stack(examples)
        low=min(np.min(v[i:i+2048]@B.T) for i in range(0,len(v),2048))
        assert low>=1
        threshold=np.concatenate([(h[i:i+2048]@B.T).min(1) for i in range(0,len(h),2048)])
        for e in (0,.025):
            r=h*np.exp(e)/np.maximum(q,1e-20)[:,None]
            reject=threshold*np.exp(e)<q
            ids=np.flatnonzero(~reject)
            for x in X:
                ids=ids[~(x<=r[ids]+1e-12).all(1)]
                if not len(ids):break
            assert len(ids)==0
            for t in original:
                if t['model']==name and float(t['e'])==e:
                    assert (reject&y&(key==t['frame'])).sum()==int(t['hit'])
                    assert (reject&~y&(key==t['frame'])).sum()==int(t['warn'])
            rec=dict(model=name,e=e,filters=len(B),mixtures=len(X),min_support=low,
                     cases=len(y),hits=(y&reject).sum(),warn=(~y&reject).sum(),
                     gain=(reject&~fixed&y).sum(),loss=(~reject&fixed&y).sum(),unresolved=len(ids))
            rows.append(rec)
            print(rec,flush=True)
    save('full_replay',rows)
if __name__=='__main__':run()
