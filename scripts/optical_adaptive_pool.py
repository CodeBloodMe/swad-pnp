"""Secondary analysis pooling by field to spend the audit budget across exposures."""
from optical_adaptive import np, Path, features, rank, SEED, FIX, save


def run():
    data = {}
    for path in sorted(Path('data/acs/adaptive').glob('*.npy')):
        field,exp = path.stem.rsplit('_',1)
        raw = np.load(path,allow_pickle=False)
        scores = features(raw[:,4:])[0]
        data[field,int(exp)] = scores,raw[:,3]>0
    assert len(data)==16
    groups = sorted({f for f,j in data})
    full,checks = [],[]
    for group in groups+['all']:
        keys = [key for key in data if group in ('all',key[0])]
        score = np.vstack([data[k][0] for k in keys])
        label = np.concatenate([data[k][1] for k in keys])
        order = np.argsort(-score[:,0])
        order = order[~label[order]]
        risk = .05 if group=='all' else .05/4
        for seed in [-1]+list(range(100)):
            cal = []
            for f,j in keys:
                entropy = ([SEED] if seed==-1 else [SEED+1,seed])+[int(f.replace('_','')),j]
                rng = np.random.default_rng(entropy)
                cal.append(rng.integers(2,size=len(data[f,j][1]))==0)
            c = np.concatenate(cal)
            ids = order[c[order]]
            n = len(ids)
            r = rank(len(c),n,risk)
            rho = max(.5,score[ids[r-1],0]) if r else np.inf
            ev0,ev1 = ~label&~c,label&~c
            flags = score[:,0]>rho
            checks.append(dict(group=group,seed=seed,rank=r,precision=rho,
                               cr=ev1.sum(),hit=(ev1&flags).sum(),unmarked=ev0.sum(),
                               warn=(ev0&flags).sum()))
            if seed!=-1:
                continue
            cut = np.partition(score[ids],n-r,axis=0)[n-r] if r else np.full(3,np.inf)
            assert rho==max(.5,cut[0])
            offset = 0
            for f,j in keys:
                s,y = data[f,j]
                sl = slice(offset,offset+len(y))
                offset += len(y)
                for i,method in enumerate(['upper','axial','median']):
                    flag = s[:,i]>(rho if i==0 else cut[i])
                    fixed = s[:,0]>FIX
                    full.append(dict(group=group,field=f,exp=j,method=method,cal_controls=n,
                        rank=r,width=(2*rho)**-.5,threshold=rho if i==0 else cut[i],
                        cr=ev1[sl].sum(),hit=(flag&ev1[sl]).sum(),unmarked=ev0[sl].sum(),
                        warn=(flag&ev0[sl]).sum(),gain=(flag&~fixed&ev1[sl]).sum(),
                        loss=(~flag&fixed&ev1[sl]).sum()))
        print(checks[-101],flush=True)
    save('adaptive_pool',full)
    save('adaptive_pool_splits',checks)
    for global_only in (False,True):
        for method in ['upper','axial','median']:
            g = [r for r in full if (r['group']=='all')==global_only and r['method']==method]
            print(global_only,method,[int(sum(t[k] for t in g)) for k in ('cr','hit','unmarked','warn','gain','loss')],
                  'exposures over',sum(100*t['warn']>t['unmarked'] for t in g))
        a = [r for r in checks if (r['group']=='all')==global_only and r['seed']>=0]
        print('breaches',sum(100*t['warn']>t['unmarked'] for t in a))
        for k in ('hit','warn'):
            vals = [sum(t[k] for t in a if t['seed']==i) for i in range(100)]
            print(k,np.percentile(vals,[0,50,100]))


if __name__=='__main__':
    run()
