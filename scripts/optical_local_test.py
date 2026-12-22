"""How frequently can a stored maximizing mixture meet the reverse budget?"""
from optical_caps import grid, json, limits, rows, P, np, write

def run():
    v=grid()
    stars=rows(P/'test_stars.csv')
    proof=json.loads((P/'test_proofs.json').read_text())
    b=rows(P/'test_bounds.csv')
    results=[]
    for t,z,r in zip(stars,proof,b,strict=True):
        if int(t['valid'])!=8:continue
        h,l=limits(t)
        y=np.array(z['masses'])@v[z['ids']]
        ratios=np.sort(h/y)
        assert ratios.min()>=1-1e-10
        results.append(dict(visit=t['visit'],x=t['x'],y=t['y'],cap0=r['slack0'],cap1=r['slack1'],
                            feasible0=ratios[-1],feasible1=ratios[-2]))
    write('specific',results)
    for j in ['0','1']:
        for f in ['cap','feasible']:
            a=np.array([float(r[f+j]) for r in results])
            print(j,f,'finite',np.isfinite(a).sum(),'median',np.nanmedian(a),'within',[(g,(a<=g+1e-8).sum()) for g in [1.,1.04715546843,1.1,1.25,1.5,2.]])
        print('direct agreement at observed allowance',sum(float(r['feasible'+j])<=float(r['cap'+j])+1e-8 for r in results))
    for split in ['prefix','additional']:
        rr=[t for t in rows(P.parent/'extension/optical_kwon_classical.csv') if t['split']==split]
        print(split,[sum(int(t[f]) for t in rr) for f in ['marked','other','hit','warn']])
if __name__=='__main__':run()
