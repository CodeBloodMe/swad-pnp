"""Retrospective upper bound for one common threshold meeting every field budget."""
from optical_adaptive import np, Path, features, SEED, save

import csv

def secondary(samples):
    with open('phase4_final/optical_adaptive_pool_splits.csv') as f:
        adaptive = {(r['group'],int(r['seed'])):r for r in csv.DictReader(f)}
    rows = []
    for seed in range(100):
        tests = {}
        for (field,j),(y,s) in samples.items():
            rng = np.random.default_rng([SEED+1,seed,int(field.replace('_','')),j])
            ev = rng.integers(2,size=len(y))!=0
            tests.setdefault(field,[]).append(np.column_stack([y[ev],s[ev]]))
        cuts = []
        for parts in tests.values():
            a = np.vstack(parts)
            z = a[a[:,0]==0,1]
            cuts.append(np.partition(-z,len(z)//100)[len(z)//100]*-1)
        common = max(cuts)
        for field,parts in tests.items():
            a = np.vstack(parts)
            y = a[:,0]>0
            f = a[:,1]>common
            rec = adaptive[field,seed]
            assert int(rec['cr'])==y.sum() and int(rec['unmarked'])==(~y).sum()
            assert 100*(f&~y).sum()<=(~y).sum()
            rows.append(dict(seed=seed,field=field,threshold=common,hit=(y&f).sum(),warn=(~y&f).sum(),
                             adaptive_hit=rec['hit'],adaptive_warn=rec['warn'],unmarked=rec['unmarked']))
    save('adaptive_oracle_splits',rows)
    gains = []
    for i in range(100):
        group = rows[i*4:i*4+4]
        if all(int(r['adaptive_warn'])*100<=int(r['unmarked']) for r in group):
            gains.append(sum(int(r['adaptive_hit'])-r['hit'] for r in group))
    print('compliant',len(gains),'gain',np.percentile(gains,[0,50,100]))

def run():
    frames = {}
    samples = {}
    for path in sorted(Path('data/acs/adaptive').glob('*.npy')):
        field,exp = path.stem.rsplit('_',1)
        raw = np.load(path,allow_pickle=False)
        rng = np.random.default_rng([SEED,int(field.replace('_','')),int(exp)])
        samples[field,int(exp)] = raw[:,3]>0,features(raw[:,4:])[0][:,0]
        z = raw[rng.integers(2,size=len(raw))!=0]
        frames.setdefault(field,[]).append(np.column_stack([z[:,3],features(z[:,4:])[0]]))
    assert len(frames)==4
    rows = []
    for i,name in enumerate(['upper','axial','median'],1):
        cuts = {}
        for field,parts in frames.items():
            data = np.vstack(parts)
            v = np.sort(data[data[:,0]==0,i])[::-1]
            cuts[field] = v[len(v)//100]
        for rule in ('common','field'):
            for field,parts in frames.items():
                data = np.vstack(parts)
                y = data[:,0]>0
                threshold = max(cuts.values()) if rule=='common' else cuts[field]
                flag = data[:,i]>threshold
                assert 100*(flag&~y).sum() <= (~y).sum()
                rows.append(dict(method=name,rule=rule,field=field,threshold=threshold,
                                 cr=y.sum(),hit=(flag&y).sum(),unmarked=(~y).sum(),
                                 warn=(flag&~y).sum()))
            print(name,rule,max(cuts.values()),sum(r['hit'] for r in rows[-4:]),
                  sum(r['warn'] for r in rows[-4:]))
    save('adaptive_oracle',rows)
    secondary(samples)

if __name__=='__main__':
    run()
