"""Directional robustness probes and exposure-level sensitivity from archived ACS counts."""
from optical_paired import D, neg, pairs, group, count, save, out, np, combinations
import csv


def simplex_negative(A):
    # On the smallest support of a simplex minimizer, the bordered
    # stationarity system is nonsingular. A null direction would preserve
    # the objective up to a boundary point with smaller support.
    for size in range(2, 5):  # diagonal is positive
        for face in combinations(range(4), size):
            T = np.ones((size+1, size+1))
            T[-1, -1] = 0
            T[:-1, :-1] = A[np.ix_(face, face)]
            try:
                x = np.linalg.solve(T, np.eye(size+1)[-1])[:-1]
            except np.linalg.LinAlgError:
                continue
            if min(x) >= 0 and x @ T[:-1, :-1] @ x < -1e-11:
                return True
    return False


def failed(L, H, z):
    rejected = set()
    for i,j,r,s,d,b,e,f in pairs:
        A = np.array([[H[i],-z,-L[d],H[e]], [-z,H[j],H[f],-L[b]],
                      [-L[d],H[f],H[r],-z], [H[e],-L[b],-z,H[s]]])
        if simplex_negative(A):
            rejected.add(d)
    return rejected


def probe(label, t, L, H, z):
    # Each group depends on a distinct pair of lowers. All groups can
    # therefore be evaluated in parallel for the four possible local masks.
    assert z <= np.min(np.sqrt(H*H[neg]))
    masks = np.tile(L, (4, 1))
    masks[1, group] = masks[3, group] = 0
    masks[2, neg[group]] = masks[3, neg[group]] = 0
    failures = [failed(l,H,z) for l in masks]
    counts = count(masks,np.tile(H,(4,1)),z)
    assert [len(x) for x in failures] == counts.tolist(), (label,t,counts,failures)
    base, left, right, both = failures
    assert both <= left <= base and both <= right <= base
    singles = len(base - (left & right))
    rows = []
    for k in range(8):
        need = max(0,len(base)-k)
        cost = need + max(0, need-singles) if len(both)<=k else None
        # Construct a minimizing assignment and test it in production code.
        if cost is not None:
            witness = L.copy()
            for d in sorted(base-both,key=lambda d:(d in left and d in right,d))[:need]:
                if d not in left:
                    witness[d] = 0
                elif d not in right:
                    witness[neg[d]] = 0
                else:
                    witness[[d,neg[d]]] = 0
            assert (witness==0).sum()==cost
            assert count(witness[None],H[None],z)[0]<=k
        rows.append(dict(family=label,t=t,excess=z-1,k=k,rejections=len(base),
                         single_fix=singles,double_only=len(base-both)-singles,
                         min_suppressions=cost,within_budget=int(cost is not None and cost<=k)))
    return rows


def run():
    M = np.cosh(D @ np.array([.25,.75]))
    rows = probe('separated',0,M,M,1+1/64)
    loose = M.copy()
    loose[(D[:,0]==0)&(abs(D[:,1])>=1)] += 1
    stress = []
    for z in [1+2.**(-i) for i in range(6,15)]:
        reject = failed(loose,loose,z)
        assert len(reject)==count(loose[None],loose[None],z)[0]
        stress.append(dict(excess=z-1,failed_groups=len(reject),pass_at_four=int(len(reject)<=4)))
    assert stress[-1]['pass_at_four']
    save('loose_caps',stress)
    for i in range(3,10):
        t = 2.**-i
        P = np.cosh(D @ np.array([t,1.]))
        rows += probe('near_tie',t,P-t**3,P+t**3,1+t*t/8)
    for row in rows:
        k, t = row['k'], row['t']
        if not t:
            assert row['min_suppressions'] == max(0,14-2*k)
        elif t <= 1/32 and k >= 4:
            assert row['min_suppressions'] == 7-k
    save('direction',rows)
    print(stress)
    with (out/'optical_acs.csv').open() as f:
        by_id = {(r['field'],r['exposure'],float(r['width']),r['method']):r
                 for r in csv.DictReader(f)}
    ids = sorted({key[:2] for key in by_id})
    assert len(ids)==16
    exposure = []
    for field,exp in ids:
        def get(w,m,key):
            return int(by_id[field,exp,w,m][key])
        widths = (.5,.66688,.8)
        assert len({get(w,m,'cr') for w in widths for m in ['upper','B4']})==1
        n = get(.66688,'B4','cr')
        lo,mid,hi = [get(w,'B4','cr_flags') for w in widths]
        diff = mid-get(.66688,'upper','cr_flags')
        exposure.append(dict(field=field,exposure=exp,n=n,narrow=lo,primary=mid,
                             broad=hi,net_width=hi-lo,net_rule=diff,
                             width_pp=100*(hi-lo)/n,rule_pp=100*diff/n))
    save('acs_sensitivity',exposure)
    for key in ['net_width','net_rule','width_pp','rule_pp']:
        v = np.array([r[key] for r in exposure])
        print(key,v.sum(),v.min(),np.median(v),v.max(),(v!=0).sum())


if __name__ == '__main__':
    run()
