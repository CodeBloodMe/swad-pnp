"""Post hoc matched comparisons on stored measurements. No fitting to test targets."""
from optical_noise import rays, np, cube, floors, dihedral, norm, lift, evaluate
from optical_caps import limits, P, Model, rows, write, json

def run():
    w=rays()
    even=cube('F606W')[:,::2]
    guard=dihedral(floors(even))
    base=norm(even.reshape(-1,8),w)
    robust=norm(guard,w)
    assert (base>=robust-1e-8).all() and np.all(robust>0)
    factor=base/robust
    model=Model(guard)
    scalar=factor.max()
    print('scales',len(guard),np.percentile(factor,[0,50,100]),flush=True)
    trans=lift(w*((1+1e-10)/base)[:,None])
    tests=[]
    proofs=[]
    for split in ('test','extra'):
        for r,b,n in zip(rows(P/(split+'_stars.csv')),rows(P/(split+'_bounds.csv')),rows(P/(split+'_noise.csv')),strict=True):
            assert all(r[k]==b[k]==n[k] for k in ('visit','x','y'))
            h,_=limits(r)
            z=np.where(np.isfinite(h),[float(r['v'+str(j)]) for j in range(8)],np.nan)
            raw=evaluate(trans,z,float(r['read']))
            direct=(raw*factor).min()
            assert np.isclose(direct,float(n['safe_direct']),rtol=1e-9)
            optimum,p=model.upper(h)
            assert optimum<=float(n['safe_box'])*(1+1e-7)
            proofs.append(p)
            tests.append(dict(split=split,**{k:r[k] for k in ('visit','field','x','y','saturated','observed')},
                geo=float(b['geo']),original=float(b['u']),guard_lp=optimum,guard_bank=float(n['safe_box']),
                pooled=float(n['pool_direct']),raw=raw.min(),uniform=raw.min()*scalar,guard=direct,site=float(n['safe_site'])))
    write('guard_cost_targets',tests)
    (P/'guard_cost_certificates.json').write_text(json.dumps(proofs,separators=(',',':'))+'\n')
    write('guard_cost_scales',[dict(index=i,base=a,guard=b,scale=c) for i,(a,b,c) in enumerate(zip(base,robust,factor))])
    return summarize(tests)

def summarize(tests):
    result=[]
    for split in ('test','extra'):
        targets=[r for r in tests if r['split']==split]
        clipped=[r for r in targets if r['saturated']=='1']
        group=[r for r in targets if r['saturated']=='0']
        print(split,'saturated',len(clipped),'finite',sum(np.isfinite(float(r['guard_lp'])) for r in clipped))
        assert all(np.isfinite(float(r['guard_lp'])) for r in clipped)
        field=np.array([r['field'] for r in group])
        names=np.unique(field)
        assert len(names)==12 and len(group)==(540 if split=='test' else 1706)
        def col(k):return np.array([float(r[k]) for r in group])
        print('undercuts',int(sum(col('guard_lp')<col('observed'))))
        for a,b in [('guard','original'),('guard','geo'),('guard','uniform'),('guard','raw'),('guard','pooled'),
                    ('guard','site'),('guard_lp','original'),('guard_bank','guard_lp'),('guard_lp','geo')]:
            d=np.log(col(a)/col(b))
            assert np.isfinite(d).all()
            med=np.array([np.median(d[field==name]) for name in names])
            changes=100*np.expm1(med)
            row=dict(split=split,num=a,den=b,n=len(d),pooled=100*np.expm1(np.median(d)),lower=int(sum(med<0)),
                field_min=changes.min(),field_max=changes.max(),equal_weight=100*np.expm1(med.mean()),
                loo_min=100*np.expm1((med.sum()-med.max())/11),loo_max=100*np.expm1((med.sum()-med.min())/11))
            result.append(row)
            print(a,b,*[round(x,4) for x in list(row.values())[4:]])
    return result

if __name__=='__main__':
    import sys
    if '--offline' in sys.argv:
        results=summarize(rows(P/'guard_cost_targets.csv'))
        existing=rows(P/'guard_cost_summary.csv')
        for a,b in zip(results,existing,strict=True):
            for key in a:
                assert str(a[key])==b[key] or np.isclose(float(a[key]),float(b[key]))
    else:
        write('guard_cost_summary',run())
