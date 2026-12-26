"""Select a common-factor comparator by calibration targets only, correcting J for subset size."""
from optical_guard_cost import np,rays,rows,P,limits,lift,evaluate,write
def study():
    w=rays()
    scale=rows(P/'guard_cost_scales.csv')
    base=np.array([float(r['base']) for r in scale])
    factors=np.array([float(r['scale']) for r in scale])
    order=factors.argsort(kind='stable')
    d=factors[order]
    trans=lift((w*((1+1e-10)/base)[:,None])[order])
    def raw(star):
        h,_=limits(star)
        z=np.where(np.isfinite(h),[float(star['v'+str(j)]) for j in range(8)],np.nan)
        s,q,t=trans
        good=np.isfinite(z)
        values=(q@np.where(good,z,0)+.5*float(star['read'])**2*(q*q).sum(-1)+t)/s
        return np.where((q[0][:,~good]==0).all(1),values,np.inf)
    cal=np.stack([raw(r) for r in rows(P/'cal_stars.csv')])
    reference=cal.min(axis=(1,2))
    assert len(cal)==552 and np.isfinite(reference).all() and reference.min()>0
    score=np.full(len(d),np.inf)
    for end in np.r_[np.flatnonzero(np.diff(d))+1,len(d)]:
        # Removing filters also decreases the log multiplicity penalty.
        penalty=np.log(end/len(d))/trans[0][:,:end]
        result=(cal[:,:,:end]+penalty).min(axis=(1,2))*d[end-1]
        assert result.min()>0
        score[end-1]=np.mean(np.log(result/reference))
    j=score.argmin()
    assert np.isfinite(score[j])
    cut=d[j]
    use=d<=cut
    smaller=lift((w*((1+1e-10)/base)[:,None])[order][use]*cut)
    print('selected',cut,use.sum(),np.exp(score[j]))
    target=rows(P/'guard_cost_targets.csv')
    stars=rows(P/'test_stars.csv')+rows(P/'extra_stars.csv')
    outputs=[]
    for r,star in zip(target,stars,strict=True):
        assert all(r[k]==star[k] for k in ('visit','x','y'))
        v=raw(star)
        guard=float(r['guard'])
        reduced=cut*max(0,(v[:,use]+np.log(use.mean())/trans[0][:,use]).min())
        assert np.isclose(guard,max(0,(v*d).min()))
        h,_=limits(star)
        z=np.where(np.isfinite(h),[float(star['v'+str(j)]) for j in range(8)],np.nan)
        direct=evaluate(smaller,z,float(star['read'])).min()
        assert np.isclose(reduced,direct)
        outputs.append(dict(split=r['split'],field=r['field'],visit=r['visit'],x=r['x'],y=r['y'],
                            saturated=r['saturated'],subset=reduced,guard=guard))
    write('guard_subset',outputs)
    summary=[]
    for split in ['test','extra']:
        data=[r for r in outputs if r['split']==split and r['saturated']=='0']
        finite=[r for r in data if np.isfinite(r['subset'])]
        sat=[r for r in outputs if r['split']==split and r['saturated']=='1']
        gaps=np.array([np.log(r['guard']/r['subset']) for r in finite])
        fields=np.array([r['field'] for r in finite])
        med=np.array([np.median(gaps[fields==f]) for f in np.unique(fields)])
        row=dict(split=split,factor=cut,retained=use.sum(),n=len(data),finite=len(finite),sat=len(sat),
                 sat_finite=sum(np.isfinite(r['subset']) for r in sat),change=100*np.expm1(np.median(gaps)),
                 field_min=100*np.expm1(med.min()),field_max=100*np.expm1(med.max()))
        print(row)
        summary.append(row)
    write('guard_subset_summary',summary)
if __name__=='__main__':study()
