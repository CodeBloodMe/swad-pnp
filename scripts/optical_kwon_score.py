"""Cross-filter test using each filter's complete response dictionary."""
from optical_response_minimax import np, W, R2, I, library, load, save, csv
from optical_response_lp import certify, out, read
from optical_kwon_extract import bands, dest

guards = (0, .025)


def inputs(band):
    with (out / 'optical_kwon_samples.csv').open() as f:
        frames = [r for r in csv.DictReader(f) if r['frame'].startswith(band+'_')]
    samples, slices = [], {}
    n = 0
    for row in frames:
        key = row['frame']
        x = np.load(dest / (key+'.npy'), allow_pickle=False)
        assert len(x) == int(row['peaks']) and x[:,3].sum() == int(row['marked'])
        samples.append(x)
        slices[key] = slice(n, n+len(x))
        n += len(x)
    a = np.vstack(samples)
    z = a[:,4:]
    err = 5*np.sqrt(abs(z)+25)
    q = np.maximum(z[:,0]-err[:,0], 0)
    h = np.maximum(z[:,1:]+err[:,1:], 1)[:,I]
    A = np.concatenate([load(e,band.upper()) for e in ('SM3','SM4')])
    v = np.vstack(library(A,range(-6,7)))
    assert len(v) == len(A)*90*169 and v.min() > 0
    print(band, len(frames), n, 'marked', int(a[:,3].sum()), flush=True)
    return slices, a[:,3]>0, q, h, v


def pointwise(q, h, v, band):
    # Search starts from existing nonnegative directions. Recompute their
    # normalization on this band. Every final decision needs a witness.
    bank = np.array([[float(r[f'w{i}']) for i in range(8)]
                     for r in read('bank') if r['model'] == 'wide'])
    bmin = np.min([(v[i:i+2048] @ bank.T).min(0) for i in range(0,len(v),2048)], 0)
    bank *= ((1+1e-10)/bmin)[:,None]
    r = h / np.maximum(q[:,None], 1e-20)
    reject, proof = certify(v, bank, np.vstack([r*np.exp(e) for e in guards]))
    save('kwon_proof_'+band, proof)
    return np.split(reject, len(guards))


def score(band):
    slices, y, q, h, v = inputs(band)
    point = pointwise(q,h,v,band)
    w = W[W[:,R2>2].sum(1)==0][:,I]
    assert w.shape == (12,8)
    r2 = w@R2[I]
    deficits = -np.log(v) @ w.T
    b = deficits.max(0) + 1e-10
    rho = max(b/r2)
    profile = (deficits / r2).max(1)
    base = np.log(h) @ w.T
    rows = []
    for e, lp in zip(guards,point,strict=True):
        delta = np.log(np.maximum(q,1e-20))[:,None] - e - base
        crit = (delta/r2).max(1)
        geo = (delta > b).any(1)
        assert not ((crit > rho) & ~geo).any() and not (geo & ~lp).any()
        rules = [('gaussian',crit>rho,rho,0), ('geometric',geo,'',0), ('point',lp,'',0)]
        if not e:
            count = int((lp & ~y).sum())
            # A strict threshold excludes ties at the first inadmissible warning.
            oracle = max(0, np.sort(crit[~y])[::-1][count]) if count < (~y).sum() else 0
            assert ((crit > oracle) & ~y).sum() <= count
            for rule, value in [('transfer',.5/.66688**2),('retrospective',oracle)]:
                rules.append((rule,crit>value,value,int((profile>value).sum())))
        for rule, flag, value, misses in rules:
            print(band,e,rule,(flag&y).sum(),(flag&~y).sum(),value,misses,flush=True)
            for key, j in slices.items():
                a, m, z = flag[j], y[j], lp[j]
                rows.append(dict(band=band,e=e,frame=key,rule=rule,rho=value,
                                 profiles=len(v),excluded=misses,marked=m.sum(),other=(~m).sum(),
                                 hit=(m&a).sum(),warn=(~m&a).sum(),gain=(m&z&~a).sum(),
                                 loss=(m&~z&a).sum(),new_warn=(~m&z&~a).sum(),lost_warn=(~m&~z&a).sum()))
    return rows


if __name__ == '__main__':
    rows = []
    for band in bands:
        rows.extend(score(band))
        save('kwon_science',rows)
