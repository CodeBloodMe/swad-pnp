"""Certify minimax factors at gamma=1 using integers and fractions on stored FITS samples.

Solver supports propose a square system. Reconstruct both the signed filter
and matching witness over the rationals. Screen easy inequalities by integer
dot products with outward rounding, checking all others exactly.
"""
from fractions import Fraction as Q
from itertools import combinations
import json
from optical_response_minimax import np, COORD, load, save, csv
from optical_response_lp import out


def read(name):
    with (out / ('optical_'+name+'.csv')).open() as f:
        return list(csv.DictReader(f))


def integers(A, offsets):
    raw = np.stack([A[:,::2,50+y+4*COORD[:,0],50+x+4*COORD[:,1]]
                    for y in offsets for x in offsets],axis=2).reshape(-1,9).astype(float)
    # Every original component is a finite, positive, binary32 number.
    assert np.isfinite(raw).all() and raw.min()>0
    exp = 24-int(np.frexp(raw.min())[1])
    assert exp < 60 and raw.max()*2**exp < 2**52
    Z = (raw*2**exp).astype(np.int64)
    assert (Z*2.**(-exp)==raw).all()
    return Z


def solve(rows):
    n = len(rows)
    assert all(len(r)==n+1 for r in rows)
    for i in range(n):
        j = next(j for j in range(i,n) if rows[j][i])
        rows[i],rows[j] = rows[j],rows[i]
        rows[i] = [t/rows[i][i] for t in rows[i]]
        for j in range(n):
            if i!=j:
                rows[j] = [a-rows[j][i]*b for a,b in zip(rows[j],rows[i])]
    return [r[-1] for r in rows]


def witness(Z, w, cols, index, g, f):
    q,p = [[int(t[index]) for t in cols if float(t[key])>0] for key in ('q','p')]
    def vals(i):
        return [Q(int(Z[j,i+1]),int(Z[j,0])) for j in q+p]
    # Unit center for scene 1, variable center for scene 2.
    mat = [[Q(1)]*len(q)+[Q(0)]*len(p)+[Q(1)]]
    for i in np.flatnonzero(w):
        mat.append([a if j<len(q) else -a for j,a in enumerate(vals(i))]+[Q(0)])
    x = solve(mat)
    assert min(x)>=0 and sum(x[:len(q)])==1
    r = sum(x[len(q):])
    a,b = [],[]
    for i in range(8):
        t = [u*v for u,v in zip(x,vals(i))]
        a.append(sum(t[:len(q)]))
        b.append(sum(t[len(q):]))
    ga = [i for i in range(8) if b[i]>a[i]]
    fb = [i for i in range(8) if a[i]>b[i]]
    assert set(ga)<=set(g) and set(fb)<=set(f)
    return r,dict(unit=q,bright=p,masses=list(map(str,x)),loose_unit=ga,loose_bright=fb)


def upper_check(Z, w, r, proof, g, f):
    active = np.flatnonzero(w)
    mat = []
    for i in proof['unit']+proof['bright']:
        value = r if i in proof['unit'] else Q(1)
        mat.append([Q(int(Z[i,j+1]),int(Z[i,0])) for j in active]+[value])
    # Discard the single redundant row using rank, not numerical size.
    dual = [Q(0)]*8
    for i in range(len(mat)):
        try:
            weights = solve([t.copy() for j,t in enumerate(mat) if j!=i])
            break
        except StopIteration:
            continue
    else:
        raise ArithmeticError('no nonsingular dual basis')
    for j,t in zip(active,weights):
        dual[j] = t
    assert all(dual[i]<=0 for i in g) and all(dual[i]>=0 for i in f)
    c = Z[:,0]
    d = Z[:,1:]
    scale = 2**30
    while True:
        lo = [int((t*scale)//1) for t in dual]
        hi = [-int((-t*scale)//1) for t in dual]
        threshold = int((r*scale)//1)
        if (max(sum(map(abs,lo)),sum(map(abs,hi)))*int(d.max()) < 2**62
                and max(threshold,scale)*int(c.max()) < 2**62):
            break
        scale //= 2
        assert scale>0
    hard = np.flatnonzero((d@np.array(lo,np.int64)<c*scale) |
                          (d@np.array(hi,np.int64)>c*threshold))
    for i in hard:
        y = sum(int(a)*b for a,b in zip(d[i],dual))
        assert int(c[i])<=y<=r*int(c[i]),(i, float(y/int(c[i])),float(r))
    return list(map(str,dual))


def verify(Z, rows, signed, mixtures, model, k):
    d, c = np.ascontiguousarray(Z[:,1:]), Z[:,0]
    keys = set()
    coef = []
    for row in rows:
        if signed:
            g,f = [((int(row[i]),) if k else ()) for i in ('g','f')]
        else:
            g = tuple(int(i) for i in row['drop'].split('-') if i)
            f = tuple(range(8))
        keys.add((g,f))
        w = np.array([float(row[f'w{i}']) for i in range(8)])
        assert all(w[i]<=0 for i in g) and all(w[i]>=0 for i in f)
        coef.append(w)
    expected = set((g,f) for g in combinations(range(8),k)
                   for f in (combinations(range(8),k) if signed else [tuple(range(8))]))
    assert len(rows)==len(keys) and keys==expected
    bank = []
    top = Q(0)
    for row,w in zip(rows,coef):
        if signed:
            sub = [t for t in mixtures if all(t[i]==row[i] for i in ('model','k','g','f'))]
            g,f = [([int(row[i])] if k else []) for i in ('g','f')]
            index='idx'
        else:
            sub = [t for t in mixtures if all(t[i]==row[i] for i in ('model','k','index'))]
            g = [int(i) for i in row['drop'].split('-') if i]
            f = list(range(8))
            index='row'
        try:
            r, proof = witness(Z,w,sub,index,g,f)
            dual = upper_check(Z,w,r,proof,g,f)
        except Exception:
            print(model,k,g,f,w,flush=True)
            raise
        bank.append(dict(g=g,f=f,filter=dual,value=str(r),witness=proof))
        if r>top:
            top = r
            winner = proof
    r = top
    proof = winner
    print(model,k,'known' if signed else 'universal',float(r),len(proof['loose_bright']),flush=True)
    label = 'signed' if signed else 'universal'
    result = dict(model=model,k=k,kind=label,programs=len(rows),profiles=len(Z),lower=float(r),upper=float(top),
                  unit=len(proof['loose_unit']),bright=len(proof['loose_bright']),same=int(len(proof['loose_bright'])<=k))
    return result,dict(model=model,k=k,kind=label,lower=str(r),upper=str(top),witness=proof,filters=bank)


def run():
    A = np.concatenate([load(e) for e in ('SM3','SM4')])
    results, certificates = [], []
    for model, offsets in [('core',range(-2,2)),('wide',range(-6,7))]:
        Z = integers(A,offsets)
        for signed in (False,True):
            bank = read('signed_filter' if signed else 'universal_bank')
            mix = read('signed_mixture' if signed else 'universal_dual')
            for k in range(2 if signed else 8):
                rows = [r for r in bank if r['model']==model and int(r['k'])==k]
                row,proof = verify(Z,rows,signed,mix,model,k)
                if k>=2:
                    assert row['same']
                results.append(row)
                certificates.append(proof)
    save('response_exact',results)
    (out/'optical_response_rational.json').write_text(json.dumps(certificates,indent=1)+'\n')


if __name__=='__main__':
    run()
