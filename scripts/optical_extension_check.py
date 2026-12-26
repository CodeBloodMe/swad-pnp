"""Recompute paired estimates and audit extra data, solver certificates and optical margins."""
from optical_noise import *
from optical_field_results import load as replay
from optical_caps import grid
import sys

def paired(split,proofs):
    stars=rows(P/(split+'_stars.csv'))
    results=rows(P/(split+'_noise.csv'))
    base=rows(P/(split+'_bounds.csv'))
    guard=rows(P/(split+'_focus_guard1.csv'))
    data=[]
    for a,b,c,e in zip(stars,results,base,guard,strict=True):
        assert all(a[k]==b[k]==c[k]==e[k] for k in ('visit','x','y'))
        assert abs(float(c['geo'])/float(b['geo'])-1)<1e-8
        data.append(dict(**b,lp=c['u'],broad=e['u']))
    assert len(data)==(575 if split=='test' else 1721)
    delta=json.loads((P/'reference_results.json').read_text())['radius']
    out=[]
    for sat in ('0','1'):
        sub=[r for r in data if r['saturated']==sat]
        get=lambda key:np.array([float(r[key]) for r in sub])
        field=np.array([r['field'] for r in sub])
        p=get('prediction')
        y=get('observed')
        if sat=='0':
            print(split,len(sub),np.isfinite(p).sum(),(np.abs(np.log(y/p))<=delta).sum(),flush=True)
        for key in ('lp','safe_direct','pool_direct','era_direct','broad'):
            u=get(key)
            good=np.isfinite(u)
            known=good&np.isfinite(p)
            row=dict(sat=sat,method=key,n=len(sub),finite=good.sum(),refs=known.sum(),below_L=(u<p*np.exp(-delta)).sum(),
                within=(known&(u>=p*np.exp(-delta))&(u<p*np.exp(delta))).sum(),below_obs=(u<y).sum() if sat=='0' else '')
            for other in ['geo','lp','pool_site','safe_site']:
                denominator=get(other)
                paired=good&np.isfinite(denominator)
                assert (denominator[paired]>0).all() and (u[paired]>0).all()
                ratio=np.log(u[paired]/denominator[paired])
                row['vs_'+other]=np.exp(np.median(ratio))
                stats=np.array([np.median(ratio[field[paired]==f]) for f in np.unique(field[paired])])
                row['fields_'+other]=len(stats)
                row['equal_'+other]=np.exp(stats.mean())
                row['p95_'+other]=np.exp(np.quantile(np.random.default_rng(14074).choice(stats,(20000,len(stats))).mean(1),.95))
            out.append(row)
            print(sat,key,row['finite'],row['below_L'],row['within'],row['below_obs'],*[round(row[x],5) for x in ['vs_geo','vs_lp','equal_lp','p95_lp','vs_pool_site','vs_safe_site']],flush=True)
    if proofs:
        _,record=replay(split,grid())
        write(split+'_recheck',[record])
    write(split+'_paired',out)
def main():
    assert len(rows(P/'extra_hashes.csv'))==120
    assert len(rows(P/'extra_frames.csv'))==24
    assert len(rows(P/'extra_screen.csv'))==12
    assert len(rays())==424
    assert len(rows(P/'box_misses.csv'))==200
    assert len(rows(P/'rate.csv'))==10
    transfer=rows(P/'robust_transfer.csv')
    focus=rows(P/'focus_guard.csv')
    assert [int(r['miss']) for r in transfer if r['kind']=='symmetric']==[0,0,1]
    assert [int(r['miss']) for r in focus if r['sym']=='1']==[0,0,0]
    assert sum(int(r['n']) for r in focus if r['sym']=='1')==669240
    assert len(rows(P/'extra_stars.csv'))==1721
    assert sum(int(r['saturated']) for r in rows(P/'extra_stars.csv'))==15
    assert not set(r['visit'] for r in rows(P/'extra_frames.csv')) & set(r['frame'][:6] for r in rows(P/'old_pointings.csv'))
    for split in ['test','extra']:
        paired(split,'--replay' in sys.argv and split=='extra')
if __name__=='__main__':main()
