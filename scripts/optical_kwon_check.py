"""Reconstruct both optical certificates and all baseline decisions without fitting LPs."""
from optical_kwon_score import inputs, bands, guards, np, W, R2, I, out, csv, save


def records(name):
    with (out / ('optical_kwon_'+name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def replay(band):
    frames, y, q, h, v = inputs(band)
    B, X = [], []
    for row in records('proof_'+band):
        z = np.array([float(row[f'x{i}']) for i in range(8)])
        if row['rule'] == 'dual':
            assert min(z)>=0
            B.append(z)
            continue
        if row['rule'] == 'sample':
            x = v[int(row['id'])]
        else:
            assert row['rule']=='mixture'
            terms = [u.split('=') for u in row['id'].split()]
            p = np.array([float(t) for _,t in terms])
            assert p.min()>=0 and abs(p.sum()-1)<1e-12
            x = (p/p.sum()) @ v[[int(i) for i,_ in terms]]
        assert abs(x-z).max()<1e-10
        X.append(x)
    filters = np.stack(B)
    low = min((v[i:i+2048]@filters.T).min() for i in range(0,len(v),2048))
    assert low>=1
    threshold = np.concatenate([(h[i:i+2048]@filters.T).min(1) for i in range(0,len(h),2048)])
    w = W[(W[:,R2>2]==0).all(1)][:,I]
    r2 = w@R2[I]
    logv = np.log(v)@w.T
    logh = np.log(h)@w.T
    report = []
    for e in guards:
        factor = np.exp(e)
        reject = q>factor*threshold
        ids = np.flatnonzero(~reject & (q>0))
        ratios = factor*h/np.maximum(q[:,None],1e-20)
        for x in X:
            ids = ids[(x>ratios[ids]+1e-12).any(1)]
            if not len(ids):
                break
        assert len(ids)==0
        rows = [r for r in records('science') if r['band']==band and float(r['e'])==e]
        rules = ['point','geometric','gaussian'] if e else ['point','geometric','gaussian','transfer','retrospective']
        assert len(rows)==len(frames)*len(rules)
        for method in rules:
            target = [r for r in rows if r['rule']==method]
            assert sorted(t['frame'] for t in target)==sorted(frames)
            if method=='point':
                flags = reject
            elif method=='geometric':
                flags = q>factor*np.exp((logh-logv.min(0)+1e-10).min(1))
            else:
                rho, = {float(t['rho']) for t in target}
                excluded = ((logv+rho*r2).min(1)<0).sum()
                assert all(int(t['excluded'])==excluded for t in target)
                if method=='gaussian':
                    assert excluded==0 and abs(rho-max((1e-10-logv.min(0))/r2))<1e-12
                if method=='transfer':
                    assert abs(rho-.5/.66688**2)<1e-12
                if method=='retrospective':
                    # Form critical values again to preserve strict equality at ties.
                    scores = ((np.log(np.maximum(q,1e-20))[:,None]-logh)/r2).max(1)
                    flags = scores>rho
                    budget = (~y&reject).sum()
                    assert (~y&flags).sum()<=budget and (rho==0 or ((scores>=rho)&~y).sum()>budget)
                else:
                    flags = q>factor*np.exp((logh+rho*r2).min(1))
            for t in target:
                j = frames[t['frame']]
                a,m,z = flags[j],y[j],reject[j]
                assert [int(t[k]) for k in ('hit','warn','gain','loss','new_warn','lost_warn')] == [
                    (a&m).sum(), (a&~m).sum(), (z&m&~a).sum(), (~z&m&a).sum(),
                    (z&~m&~a).sum(), (~z&~m&a).sum()]
        rec = dict(band=band,e=e,frames=len(frames),profiles=len(v),cases=len(y),filters=len(B),
                   mixtures=len(X),min_support=low,hit=(reject&y).sum(),warn=(reject&~y).sum(),unresolved=len(ids))
        print(rec,flush=True)
        report.append(rec)
    return report


if __name__=='__main__':
    save('kwon_replay',[r for band in bands for r in replay(band)])
