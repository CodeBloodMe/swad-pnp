"""Two-sided loose-cap budgets. Solve small-budget signed filter programs at gamma=1.
Check both bounds at gamma=1+1e-8 to avoid pretending floating equalities are exact.
"""
from itertools import combinations
from optical_universal_check import np, load, library, read, save
from scipy.optimize import linprog

gamma = 1.00000001


def signed(v, g, f):
    # w=u-z. It is nonpositive on g and nonnegative on f.
    bounds = [(0 if i in f else None, 0 if i in g else None) for i in range(8)]
    ids = np.unique(np.r_[v.argmin(0),v.argmax(0),v.sum(1).argmin(),v.sum(1).argmax()])
    for _ in range(150):
        a = v[ids]
        n = len(ids)
        mat = np.vstack([np.column_stack([-a,np.zeros(n)]),np.column_stack([a,-np.ones(n)])])
        fit = linprog(np.r_[np.zeros(8),1.],A_ub=mat,b_ub=np.r_[-np.ones(n),np.zeros(n)],
                      bounds=bounds+[(1-1e-5,None)], method='highs',
                      options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
        if not fit.success:
            raise ArithmeticError(fit.message)
        w = fit.x[:-1]
        b = v@w
        if b.min()>=1-1e-9 and b.max()<=fit.fun+1e-9:
            break
        new = np.unique(np.r_[ids,b.argmin(),b.argmax()])
        assert len(new)>n
        ids = new
    else:
        raise ArithmeticError('constraint generation')
    # Split signed weights after optimization. Inflate only the detrimental term.
    u,z = np.maximum(w,0), np.maximum(-w,0)
    low = (v@(u-gamma*z)).min()
    assert low>0
    w = w*((1+1e-10)/low)
    upper = (v@(gamma*np.maximum(w,0)-np.maximum(-w,0))).max()
    p,q = np.maximum(-fit.ineqlin.marginals,0).reshape(2,n)
    p,q = p/p.sum(),q/q.sum()
    support = (p+q)>0
    return w, upper, fit.fun, ids[support], p[support], q[support]


def run():
    a = np.concatenate([load(e) for e in ('SM3','SM4')])
    rows, dual = [], []
    for model, off in [('core',range(-2,2)),('wide',range(-6,7))]:
        v,_ = library(a,off)
        for k in (0,1):
            for g in combinations(range(8),k):
                for f in combinations(range(8),k):
                    w, upper, r, ids, p, q = signed(v,g,f)
                    x,y = q@v[ids],p@v[ids]
                    h = np.maximum(x,r*y)
                    assert all(h[i]<=gamma*x[i] for i in range(8) if i not in g)
                    assert all(h[i]<=gamma*r*y[i] for i in range(8) if i not in f)
                    row = dict(model=model,k=k,g=g[0] if k else -1,f=f[0] if k else -1)
                    rows.append(dict(**row,gamma=gamma,lower=r,upper=upper,**{f'w{i}':t for i,t in enumerate(w)}))
                    dual.extend(dict(**row,idx=i,p=b,q=c) for i,b,c in zip(ids,p,q))
            block = [t for t in rows if t['model']==model and t['k']==k]
            print(model,k,max(t['lower'] for t in block),max(t['upper'] for t in block),flush=True)
    save('signed_filter',rows)
    save('signed_mixture',dual)


if __name__=='__main__':
    run()
