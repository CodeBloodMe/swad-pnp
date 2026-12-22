"""Replay both kinds of certificate and compute the prespecified field summaries."""
from optical_caps import grid, limits, P, write, rows, json, np
from time import perf_counter

def values(data,name):
    return np.array([float(r[name]) for r in data])

def load(split,V):
    stars=rows(P/f'{split}_stars.csv')
    bounds=rows(P/f'{split}_bounds.csv')
    proof=json.loads((P/f'{split}_proofs.json').read_text())
    ws=[]
    gaps=[]
    for t,b,p in zip(stars,bounds,proof,strict=True):
        assert all(t[j]==b[j] for j in ('visit','x','y'))
        h,_=limits(t)
        ok=np.isfinite(h)
        if not ok.any():
            assert np.isinf(float(b['u'])) and not p
            continue
        w=np.array(p['w'])
        ws.append(w)
        assert w.min()>=0 and not w[~ok].any()
        mass=np.array(p['masses'])
        assert mass.min()>=0
        u=w[ok]@h[ok]
        assert abs(u/float(b['u'])-1)<1e-10
        assert np.all(mass@V[p['ids']]<=h)
        gaps.append(u/mass.sum()-1)
    assert min(gaps)>=0 and max(gaps)<2e-7
    W=np.unique(ws,axis=0)
    low=min((V[i:i+2048]@W.T).min() for i in range(0,len(V),2048))
    assert low>=1
    print('replayed',split,len(ws),len(W),low,max(gaps),flush=True)
    return [{**t,**b} for t,b in zip(stars,bounds)],dict(split=split,count=len(ws),filters=len(W),
                  support=low,min_gap=min(gaps),max_gap=max(gaps))

def summarize(name,d,radius,crit):
    def col(s):return values(d,s)
    u,g,p,y=map(col,('u','geo','prediction','observed'))
    ok=np.isfinite(u)&np.isfinite(g)
    known=np.isfinite(p)
    obs=(col('saturated')==0)&known
    pos=obs&(y>0)
    good=(y>=p*np.exp(-radius))&(y<=p*np.exp(radius))
    complete=col('valid')==8
    median=lambda x:float(np.median(x)) if len(x) else np.nan
    row=dict(field=name,n=len(d),references=int(known.sum()),finite=int(ok.sum()),unsat=int(obs.sum()),within=int((good&obs).sum()),
           median_direct=median(abs(np.log(y[pos]/col('base')[pos]))),
           median_adjusted=median(abs(np.log(y[pos]/p[pos]))),nonpositive=int((obs&~pos).sum()),
           ratio=median(np.log(u[ok]/g[ok])),complete=int(complete.sum()),
           sufficient=int((complete&(col('slack1')<crit)).sum()),below_observed=int((obs&(u<y)).sum()))
    for key in ['u','geo','gaussian']:
        a=col(key)
        finite=np.isfinite(a)
        row.update({key+'_miss':int((a<p*np.exp(-radius)).sum()),key+'_skip':int((~finite).sum()),
                    key+'_over':int((finite&(a>=p*np.exp(radius))).sum()),
                    key+'_relative':median(a[finite&known]/p[finite&known])})
    return row

def run():
    v=grid()
    cal,ca=load('cal',v)
    test,te=load('test',v)
    write('replay',[ca,te])
    sample=[r for r in cal if r['sat']=='0']
    assert min(values(sample,'observed'))>0
    rad=float(np.quantile(abs(np.log(values(sample,'observed')/values(sample,'prediction'))),.95,method='higher'))
    c,=[float(r['gamma']) for r in rows(P.parent/'optical_critical.csv')
        if r['model']=='wide' and r['k']==r['ell']=='1']
    print('radius',rad,flush=True)
    table=[]
    for sat in ('0','1'):
        sub=[t for t in test if t['sat']==sat]
        for field in sorted(set(t['field'] for t in sub)):
            table.append(dict(sat=sat,**summarize(field,[t for t in sub if t['field']==field],rad,c)))
        agg=summarize('pooled',sub,rad,c)
        print(sat,agg,flush=True)
        table.append(dict(sat=sat,**agg))
    write('outcomes',table)
    main=[t for t in table if t['sat']=='0' and t['field']!='pooled']
    assert len(main)==12 and min(r['finite'] for r in main)>0
    scores=[[r['ratio'] for r in main],
            [(r['u_miss']-r['geo_miss'])/r['references'] for r in main if r['references']],
            [(r['u_skip']-r['geo_skip'])/r['n'] for r in main],
            [r['u_miss']/r['references'] for r in main if r['references']]]
    def analyze(vals):
        z=np.array(vals)
        idx=np.random.default_rng(14074).integers(0,len(z),(20000,len(z)))
        loo=(z.sum()-z)/(len(z)-1)
        return z.mean(),np.quantile(z[idx].mean(1),.95),loo.min(),loo.max()
    avg,upper,low,high=np.array([analyze(a) for a in scores]).T
    report=dict(radius=rad,calibration=len(sample),total=len(test),criteria=['log_ratio','difference_miss','difference_skip','absolute_miss'],
                fields=list(map(len,scores)),estimate=avg.tolist(),upper95=upper.tolist(),loo_min=low.tolist(),loo_max=high.tolist())
    print(report)
    (P/'reference_results.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':run()
