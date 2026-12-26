"""Read-only checks for the combined paper. Run at the repository root."""
from pathlib import Path
import csv, json, math, itertools
from optical_site import D, np, costs, prepare

root = Path('phase4_final')
def rows(name):
    with (root/(name+'.csv')).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))

def sums(data,*keys):
    return [sum(int(r[k]) for r in data) for k in keys]

def cameras():
    out={}
    data=rows('optical_ccd_sites')
    for frame,expected in [('C084',[4049,4049,4047,4040,217]),('C125',[3979,3968,3904,3814,76])]:
        hot=[r for r in data if frame in r['frame'] and r['group']=='all_hot']
        values=sums(hot,'envelope','pair','lost_one','narrower','narrow_floor')
        assert len(hot)==4054 and values==expected,values
        out[frame]=values
    m=json.loads((root/'optical_m45_comparison.json').read_text())
    data=rows('optical_m45_scores')
    for group,n,flags in [('persistent',8754,7390),('star',5894,0)]:
        part=[r for r in data if (int(r['star'])==-1)==(group=='persistent')]
        assert len(part)==n, (group,len(part))
        assert m['groups'][group]['fixed']['envelope']==flags
        out[group]={k:sum(float(r[k])>m['thresholds'][k] for r in part)
                    for k in ('critical','gaussian_ratio','laplace_ratio')}
        for k,x in out[group].items():
            assert x==m['groups'][group]['reference'][k], (group,k,x)
    high=[r for r in rows('optical_high') if r['stratum']=='high' and r['kind']=='scene']
    out['high']=sums(high,'n','unsaturated','full_flags','full_overwrite','two_tighter')
    assert out['high']==[44939,44903,0,44585,2],out
    first=[r for r in rows('optical_lco') if float(r['scale'])==.8 and float(r['k'])==5]
    expected={'pair':[2139,107,421,0],'base':[2153,107,421,0],
              'lower':[1215,105,176,984],'robust':[1701,105,186,452],
              'fallback':[2153,107,428,0],'lacosmic':[2700,19555,696,0]}
    for key,val in expected.items():
        data=[r for r in first if r['method']==key]
        actual=sums(data,'cr_flags','other_flags','source_flags','cr_skip')
        assert len(data)==21 and actual==val,(key,actual)
        out[key]=actual
    last=rows('optical_site_lco')
    assert not ({r['sha256'] for r in first}&{r['sha256'] for r in last})
    for method,ref in [('U',[4613,0,2492,0]),('T4',[4470,143,898,1733]),
                      ('B4',[4572,41,1278,1338]),('C4',[4470,143,898,1733])]:
        data=[r for r in last if r['method']==method]
        actual=sums(data,'cr_flags','cr_skip','repeat_flags','repeat_skip')
        assert len(data)==33 and actual==ref,(method,actual)
        assert sums(data,'n','cr','other','repeat','cr_gain','other_flags')==[137612,5399,36100,71812,0,6]
        out[method]=actual
    peaks=rows('optical_site_peaks')
    assert len(peaks)==1562
    for name,expected in [('T4',[56,128]),('B4',[11,94]),('C4',[57,128])]:
        actual=[sum(float(r['U'])-float(r[name])>1e-5*float(r['center']) for r in peaks),
                sum(math.isnan(float(r[name])) for r in peaks)]
        assert actual==expected,actual
        out[name+'_tightened_skipped']=actual
    complete=[r for r in peaks if all(math.isfinite(float(r[k])) for k in ('U','T4','B4','C4'))]
    assert len(complete)==1434
    gaps=np.array([[(float(r[k])-float(r['C4']))/float(r['center'])
                   for k in ('U','T4','B4')] for r in complete])
    gaps=np.column_stack((gaps,gaps[:,1:].min(1)))
    wins=(gaps>1e-5).sum(0).tolist()
    assert wins==[57,4,49,2] and (gaps>=-1e-5).all()
    out['complete_cases']={'n':len(complete),'comparators':['U','T4','B4','min(T4,B4)'],
                           'improvements':wins,'max_relative_gap':gaps.max(0).tolist()}
    assert len(rows('fields/box_misses'))==200
    assert sums([r for r in rows('fields/robust_transfer') if r['kind']=='symmetric' and r['filter']=='F606W'],'miss','n')==[0,288990]
    assert sums(rows('fields/extra_stars'),'saturated')==[15] and len(rows('fields/extra_stars'))==1721
    r=next(r for r in rows('fields/extra_paired') if r['sat']=='0' and r['method']=='safe_direct')
    out['guard_pct_change']=[round(100*(float(r[key])-1),2) for key in ['vs_geo','vs_lp']]
    assert out['guard_pct_change']==[-3.23,3.89]
    return out

def geometry():
    # Ordered fragments, all possible projection sign chambers in the oriented octant.
    offsets=set(map(tuple,D.astype(int)))
    pairs=[(p,r) for p,r in itertools.product(offsets,repeat=2)
           if p[0]*r[1]!=p[1]*r[0] and all((x+y)%2==0 for x,y in zip(p,r))]
    assert len(pairs)==104
    singles={(s*i,s) for i in range(3) for s in (-1,1)}
    def mid(p,r):return tuple((x+y)//2 for x,y in zip(p,r))
    for a,b in [(0,0),(0,1),(1,3),(1,2),(2,3),(1,1)]:
        def dot(p):return a*p[0]+b*p[1]
        line=[((1,0),(1,2)),((2,0),(2,2)),((1,0),(-1,2)) if 2*a<=b else ((-1,1),(1,1))]
        seven=[((-2,2),(0,2)),((-1,1),(1,1)),((-1,2),(1,2)),((0,1),(2,1)),
               ((0,2),(2,2)),((2,0),(2,2)),((-2,1),(0,1)) if 2*a<=b else ((0,1),(2,-1))]
        assert all((p,r) in pairs and min(dot(p),dot(r))>=0 for p,r in seven)
        assert all((p,r) in pairs and (b==0 or 1<=(dot(p)+dot(r))/(dot(r)-dot(p))<=3) for p,r in line)
        sites={(s*x,s*y) for p,r in seven for x,y in [mid(p,r)] for s in (-1,1)}
        assert len(sites)==14 and singles<=sites
        if (a,b)==(1,3):
            fourteen=sorted(sites)
            assert {mid(p,r) for p,r in pairs if min(dot(p),dot(r))>0}=={mid(p,r) for p,r in seven}
    # Check the lower examples at the smallest sufficient protection budget
    # for each split. Larger allowances can retain these same erasures.
    ten=sorted(singles)+[(1,-1),(1,-2),(0,-2),(-1,-2)]
    cases=[]
    for n,seq,t in [(10,ten,2.**-i) for i in range(3,10)]+[(14,fourteen,0)]:
        delta=t**3
        base=np.cosh(D@np.array([t,1.] if t else [.25,.75]))
        trial=1+(t*t/8 if t else 1/64)
        lower=np.tile(base-delta,(n//2+1,1))
        upper=np.tile(base+delta,(len(lower),1))
        for k in range(len(lower)):
            for d in seq[:k]:lower[k,(D==d).all(1)]=0
        cap,site=prepare(lower,upper)
        used=costs(lower,upper,trial,site)[:,2]
        assert (cap>=trial).all() and (used<=n-np.arange(len(lower))).all(),(n,t,cap,used)
        cases.append(dict(n=n,t=t,trial=trial,required_deletions=used.tolist()))
    return cases

if __name__=='__main__':
    print(json.dumps(dict(geometry=geometry(),cameras=cameras()),indent=2))
