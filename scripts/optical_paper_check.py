"""Checks that require only the released data. Run from the root, assertions enabled."""
from pathlib import Path
import numpy as np
import csv,gzip,json,re
from optical_pixel import verify
from optical_rigor_check import report as brackets

P=Path('phase4_final/fields')
def rows(k):
    with (P/(k+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def report():
    result={'utility':verify(),'brackets':brackets()}
    grid=rows('grid_summary')
    spatial=rows('box_misses')
    assert len({r['id'] for r in spatial})==len(spatial)==200
    assert sum(float(r['box'])<1-1e-8 for r in spatial)==106
    assert all(float(r['box'])<1-1e-8 or float(r['lower'])>=1 for r in spatial)
    ext=rows('extension_grid')
    fails=rows('grid_failures')
    evals=rows('extension_misses')
    assert len(grid)==len(ext)==11 and len(fails)==len(evals)==70
    assert {r['id'] for r in fails if r['band']=='ACS'} <= {r['id'] for r in spatial if float(r['box'])<1-1e-8}
    assert all(float(r['lower'])>=1 or float(r['upper'])<1-1e-8 for r in evals)
    assert [r['band'] for r in grid]==['ACS','F275W','F336W','F438W','F555W','F775W','F814W','F225W','F390W','F467M','F850L']
    for a,b in zip(fails,evals,strict=True):
        assert (a['band'],a['id'])==(b['band'],b['id'])
        assert float(a['lower'])<=float(b['upper'])+1e-8
        assert float(b['lower'])<=float(a['bank'])+1e-8
    for a,b in zip(grid,ext,strict=True):
        name=a['band']
        sub=[r for r in evals if r['band']==name]
        assert name==b['band'] and len(sub)==int(a['lp'])==int(b['cases'])
        assert sum(float(r['upper'])<1-1e-8 for r in sub)==int(b['miss'])
        assert sum(float(r['bank'])<1-1e-8 for r in fails if r['band']==name)==int(a['bank'])
        assert all(int(a[k])==0 for k in ['geom','uniform','unresolved','excluded'])
        proof=json.loads(gzip.decompress((P/('grid_'+name+'.json.gz')).read_bytes()))
        assert len(proof)==int(a['blocks'])
        assert sorted(i for block in proof for i in block[0])==list(range(int(a['n'])))
    for key,sl,expected in [('ACS',slice(0,1),[288990,9,1,0]),('planned',slice(1,7),[28392,29,1,1]),('exploratory',slice(7,11),[18928,32,3,1])]:
        n=sum(int(t['n']) for t in grid[sl])
        stats=[n,sum(int(t['lp']) for t in grid[sl]),sum(int(t['miss']) for t in ext[sl]),sum(int(t['bank']) for t in grid[sl])]
        assert stats==expected,(key,stats)
        result[key]=dict(zip(['tested','unrestricted_miss','extension_miss','restricted_miss'],stats))
    geometry=rows('geometry_matched')
    calibration=rows('geometry_calibration')
    W=np.array([[float(r['w'+str(j)]) for j in range(8)] for r in calibration])
    offsets=np.array([float(r['offset']) for r in calibration])
    assert W.shape==(12,8) and np.allclose(W.sum(1),1.)
    assert len(json.loads(gzip.decompress((P/'extension_certificates.json.gz').read_bytes())))==2316
    for split,ref in [('test',[540,540,422,1,1.09,3.59,4.89]),('extra',[1706,1629,1183,1,1.14,4.07,5.35])]:
        data=[r for r in rows('extension_science') if r['split']==split]
        stars=[r for r in rows(split+'_stars') if r['saturated']=='0']
        match=[r for r in geometry if r['split']==split and r['saturated']=='0']
        for a,b,c in zip(data,match,stars,strict=True):
            assert all(a[k]==b[k]==c[k] for k in ('visit','x','y'))
            z=np.array([float(c['v'+str(i)]) for i in range(8)])
            use=np.isfinite(z)&np.array([int(c['dq'+str(i)])==0 for i in range(8)])
            h=np.maximum(1,z[use]+5*np.sqrt(abs(z[use])+float(c['read'])**2))
            supported=(W[:,~use]==0).all(1)
            old=np.exp((W[supported][:,use]@np.log(h)+offsets[supported]).min())
            assert np.isclose(old,float(b['geom_S']),rtol=1e-9)
        geom=np.array([float(r['geom_S']) for r in match])
        lp,lo,hi,bank,y=[np.array([float(r[k]) for r in data]) for k in ['lp','lo','hi','bank','observed']]
        assert np.isfinite(geom).all() and (np.minimum.reduce((geom,lp,hi,bank))>=y).all()
        assert (hi/lo-1).max()<2.1e-7 and (hi/lo-1).min()>-1e-9
        assert np.all(lp<=hi*(1+3e-7)) and np.all(lo<=bank*(1+3e-7))
        def gain(n,d):return round(float(-100*np.expm1(np.median(np.log(n/d)))),2)
        actual=[len(data),int(sum(hi/bank<1-1e-5)),int(sum(hi/lp<=1+1e-5)),int(sum(hi/geom>1+1e-5)),
                gain(hi,bank),gain(bank,geom),gain(hi,geom)]
        assert actual==ref,actual
        audit=result['brackets'][split]
        for name,expected in zip(('tighter_bank','close_lp','above_geometry','below_observed'),ref[1:4]+[0],strict=True):
            assert audit[name]=={'yes':expected,'unresolved':0}
        assert len(audit['by_field'])==12
        assert all(round(x,2)==ref[4] for x in audit['bank_gain_pct'])
        assert all(round(x,2)==ref[6] for x in audit['geom_gain_pct'])
        ranges=[round(fn(r['bank'][j] for r in audit['by_field'].values()),2)
                for j,fn in enumerate((min,max))]
        assert ranges==([.83,1.98] if split=='test' else [.27,1.50]),ranges
        result[split]=dict(zip(['n','tighter_than_bank','close_to_lp','above_geometry','extension_vs_bank_pct',
                               'bank_vs_geometry_pct','extension_vs_geometry_pct'],actual))
    for stem in ['optical_limits','optical_supplement']:
        src=(Path('submission/final')/(stem+'.tex')).read_text(encoding='utf-8')
        assert r'\author{Krish}' in src and r'\input{' not in src and 'Anonymous' not in src
        refs=set(re.findall(r'\\bibitem\{([^}]+)\}',src))
        cites={item for group in re.findall(r'\\cite\{([^}]+)\}',src) for item in group.split(',')}
        assert cites==refs,(cites-refs,refs-cites)
        result[stem]={'references':len(refs),'proofs':src.count(r'\begin{IEEEproof}')}
    return result

if __name__=='__main__':print(json.dumps(report(),indent=2))
