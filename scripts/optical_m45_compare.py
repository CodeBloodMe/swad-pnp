"""Reference-only threshold comparison, pairing certificate and label audit."""
from optical_m45 import *
from optical_envelope import D
p=OUT
rows=list(csv.DictReader((p/'optical_m45_sites.csv').open()))
m=json.loads((p/'optical_m45.json').read_text())
s=m['sigma']
rho=1/(2*s*s)
card=R2==1
tri=(W>0).sum(1)==3
assert np.isclose(min(W[tri]@R2),4/3)
assert np.all((W[tri,:12]*W[tri,23:11:-1])==0)
names=['critical','pair_precision','direction_ratio','median_ratio','gaussian_ratio','laplace_ratio']
def scores(a,y,x,top):
    raw=np.stack([a[y+dy,x+dx] for dy in range(-2,3) for dx in range(-2,3)],1).astype(float)
    e=5*float(np.float32(1.4826)*np.median(abs(a-np.median(a))))
    lo=raw[:,12]-e
    v=np.delete(raw,12,axis=1)
    u=np.where(v==top,np.inf,v+e)
    b=np.log(np.where(np.isfinite(u),u,1))
    vals=(np.log(np.maximum(lo,1))[:,None]-b@W.T)/(W@R2)
    vals[(~np.isfinite(u))@(W.T>0)]=-np.inf
    precision=np.maximum(0,vals.max(1))
    pair=np.maximum(0,vals[:,~tri].max(1))
    spread=np.log(np.divide(u[:,card].max(1),u.min(1),where=np.isfinite(u.min(1)),out=np.full(len(u),np.inf)))
    cert=spread<=2*rho/3
    assert np.all((precision[cert]>rho)==(pair[cert]>rho))
    adj=np.array([6,7,8,11])
    direct=np.minimum.reduce(np.maximum(u[:,adj],u[:,23-adj]),axis=1)
    g=np.exp(-rho*R2)
    return np.stack([precision,pair,lo/direct,lo/np.median(u,axis=1),
                     lo/((v+e)@g/g.sum()),lo/(v[:,card].mean(1)+e)],axis=1),cert

refs=[read(i) for i in IDS[:6]]
hot=np.minimum.reduce(refs)>=10000
ref=blobs(refs[0])
count=sum(cdist(ref+shift,blobs(a)).min(1)<5 for shift,a in zip(m['training_shifts'],refs))
ref=ref[count>=5]
train=[]
for a,shift in zip(refs,m['training_shifts']):
    points=np.argwhere((a==limit(a))&~hot)
    pts=points[cdist(points,ref+shift).min(1)<=16]
    for i in range(2):
        for j in range(2):
            y,x=pts[(pts[:,0]%2==i)&(pts[:,1]%2==j)].T//2
            ok=(y>=8)&(x>=8)&(y<1032)&(x<1528)
            train.append(scores(a[i::2,j::2].astype('f'),y[ok],x[ok],LEVELS[2*i+j])[0])
del refs
train=np.concatenate(train)
threshold=train.max(0)
print('reference',len(train),threshold,flush=True)
test=[]
audit=[]
for frame in IDS[6:]:
    a=read(frame)
    for phase in range(4):
        group=[r for r in rows if int(r['frame'])==frame and int(r['phase'])==phase]
        y,x=np.array([[int(r['y']),int(r['x'])] for r in group]).T//2
        scores0,cert=scores(a[phase//2::2,phase%2::2].astype('f'),y,x,LEVELS[phase])
        np.testing.assert_allclose(scores0[:,0],[float(r['critical']) for r in group],atol=1e-7)
        for r,sc,c in zip(group,scores0,cert):
            audit.append({**{k:r[k] for k in ['frame','y','x','star']},'certificate':int(c),**dict(zip(names,sc))})
        test.extend(scores0)
save('optical_m45_scores',audit)
test=np.array(test)
star=np.array([int(r['star'])>=0 for r in rows])
raw=np.array([int(r['raw']) for r in rows])
assert all(all(a[k]==r[k] for k in ['frame','y','x']) for a,r in zip(audit,rows))
cert=np.array([a['certificate'] for a in audit],bool)
stable=np.array([white_row(r,'min_ref') for r in rows])
groups={'persistent':~star,'stable_top':stable,'top':~star&(raw==np.array([LEVELS[int(r["phase"])] for r in rows])),'star':star}
report={'n_reference':len(train),'thresholds':dict(zip(names,threshold)),'groups':{}}
for g,take in groups.items():
    res={'n':int(sum(take)),'certified':int(sum(cert&take)),
         'fixed':{k:sum(int(r[k]) for r,t in zip(rows,take) if t) for k in ['envelope','pair','robust','narrow','direction','median','lacosmic']},
         'reference':dict(zip(names,(test[take]>threshold).sum(0).tolist()))}
    print(g,res)
    report['groups'][g]=res
report['star_tracks']=len(set(r['star'] for r in rows if int(r['star'])>=0))
report['stable_top_all_frames']=int((raw[stable]==np.array([LEVELS[int(r["phase"])] for r in rows])[stable]).sum())
report['min_test_bright']=int(raw[~star].min())
report['unique_sites_above_5000_in_all_tests']=int((raw[~star].reshape(6,-1).min(0)>5000).sum())
report['max_star_precision']=float(test[star,0].max())
report['min_stable_precision']=float(test[stable,0].min())
(p/'optical_m45_comparison.json').write_text(json.dumps(report,indent=2))
